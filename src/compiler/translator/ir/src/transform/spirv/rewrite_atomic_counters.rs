// Copyright 2026 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//
// Emulate atomic counters with an array of coherent shader storage blocks.

use crate::ir::*;
use crate::transform::add_driver_uniforms::DriverUniforms;
use crate::*;

// Must match IMPLEMENTATION_MAX_ATOMIC_COUNTER_BUFFER_BINDINGS in libANGLE/Constants.h.
const MAX_ATOMIC_COUNTER_BUFFER_BINDINGS: u32 = 8;

pub struct Options<'a> {
    pub driver_uniforms: &'a DriverUniforms,
    pub has_atomic_counters: bool,
}

pub fn run(ir: &mut IR, options: &Options) {
    let buffers = options.has_atomic_counters.then(|| declare_buffers(&mut ir.meta));

    traverser::transformer::for_each_instruction(
        &mut ir.meta,
        &mut ir.function_entries,
        &|ir_meta, instruction| {
            transform_instruction(ir_meta, options.driver_uniforms, buffers, instruction)
        },
    );

    if options.has_atomic_counters {
        prune_atomic_counter_uniforms(&mut ir.meta);
    }
}

fn prune_atomic_counter_uniforms(ir_meta: &mut IRMeta) {
    let counters: HashSet<_> = ir_meta
        .all_global_variables()
        .iter()
        .copied()
        .filter(|&id| is_counter_pointer(ir_meta, ir_meta.get_variable(id).type_id))
        .collect();
    ir_meta.prune_global_variables(|id, _| !counters.contains(&id));
}

fn is_counter_pointer(ir_meta: &IRMeta, type_id: TypeId) -> bool {
    matches!(*ir_meta.get_type(type_id), Type::Pointer(pointee)
        if ir_meta.get_base_element_type(pointee) == TYPE_ID_ATOMIC_COUNTER)
}

fn transform_instruction(
    ir_meta: &mut IRMeta,
    driver_uniforms: &DriverUniforms,
    buffers: Option<TypedId>,
    instruction: &BlockInstruction,
) -> traverser::Transforms {
    let mut builder = instruction::Builder::<traverser::Transforms>::new();
    if let BlockInstruction::Void(OpCode::BuiltIn(BuiltInOpCode::MemoryBarrierAtomicCounter, _)) =
        instruction
    {
        if buffers.is_some() {
            builder.built_in_void(ir_meta, BuiltInOpCode::MemoryBarrierBuffer, vec![]);
        } else {
            builder.remove();
        }
        return builder.finish();
    }
    let Some(buffers) = buffers else {
        return builder.finish();
    };

    let (opcode, result) = instruction.get_op_and_result(ir_meta);
    match *opcode {
        OpCode::AccessArrayElement(base, _) | OpCode::Alias(base)
            if is_counter_pointer(ir_meta, base.type_id) =>
        {
            // Drop atomic_uint pointer ops; counter_pointer() still inspects them in ir_meta
            // to emit the replacement SSBO indexing directly at the atomic operation.
            builder.remove();
        }
        OpCode::Unary(op, pointer) => {
            let delta = match op {
                UnaryOpCode::AtomicCounter => TYPED_CONSTANT_ID_UINT_ZERO,
                UnaryOpCode::AtomicCounterIncrement => TYPED_CONSTANT_ID_UINT_ONE,
                UnaryOpCode::AtomicCounterDecrement => {
                    ir_meta.get_constant_uint_typed(u32::MAX, Precision::High)
                }
                _ => return builder.finish(),
            };
            let counter = counter_pointer(ir_meta, &mut builder, driver_uniforms, buffers, pointer);
            let mut value =
                builder.built_in_binary(ir_meta, BinaryOpCode::AtomicAdd, counter, delta);

            // AtomicCounterDecrement returns the updated value.  With counter' pointing to the
            // corresponding SSBO element, transform
            //
            //     result = AtomicCounterDecrement counter
            //
            // into
            //
            //     old    = AtomicAdd counter' 0xFFFFFFFF
            //     result = Sub old 1
            if op == UnaryOpCode::AtomicCounterDecrement {
                value = builder.sub(ir_meta, value, TYPED_CONSTANT_ID_UINT_ONE);
            }
            return builder.finish_with_result(ir_meta, result.unwrap(), value);
        }
        _ => (),
    }
    builder.finish()
}

fn declare_buffers(ir_meta: &mut IRMeta) -> TypedId {
    let counters = Field::new(
        Name::new_exact_struct_field(b"counters"),
        ir_meta.get_unsized_array_type_id(TYPE_ID_UINT),
        Precision::High,
        false,
        Decorations::new_none(),
        None,
    );
    // The block name must match kAtomicCountersBlockName in tree_ops/RewriteAtomicCounters.h.
    // TranslatorSPIRV.cpp uses FindInterfaceBlockAddedByIR to look up the block by name and
    // assign kIdAtomicCounterBlock.
    let block = ir_meta.get_struct_type_id(
        Name::new_exact(b"ANGLEAtomicCounters"),
        vec![counters],
        StructSpecialization::InterfaceBlock,
    );
    let array = ir_meta.get_array_type_id(block, MAX_ATOMIC_COUNTER_BUFFER_BINDINGS);
    let (buffers_id, buffers) = ir_meta.declare_variable(
        Name::new_exact(b"atomicCounters"),
        array,
        Precision::NotApplicable,
        false,
        Decorations::new(vec![
            Decoration::Buffer,
            Decoration::Block(BlockStorage::Std430),
            Decoration::Coherent,
        ]),
        None,
        None,
        VariableScope::Global,
    );
    ir_meta.get_variable_mut(buffers_id).is_static_use = true;
    buffers
}

fn counter_pointer(
    ir_meta: &mut IRMeta,
    builder: &mut instruction::Builder<traverser::Transforms>,
    driver_uniforms: &DriverUniforms,
    buffers: TypedId,
    mut pointer: TypedId,
) -> TypedId {
    // Monomorphization and array flattening leave at most one index per counter access.
    let mut index = None;
    while let Id::Register(id) = pointer.id {
        pointer = match ir_meta.get_instruction(id).op {
            OpCode::Alias(base) => base,
            OpCode::AccessArrayElement(base, element) => {
                debug_assert!(index.is_none());
                index = Some(element);
                base
            }
            _ => unreachable!(),
        };
    }
    let variable = ir_meta.get_variable(pointer.id.get_variable());
    let binding = get_decoration_value!(variable.decorations, Decoration::Binding).unwrap();
    let mut offset = get_decoration_value!(variable.decorations, Decoration::Offset).unwrap() / 4;

    let mut address = driver_uniforms.acb_buffer_offset(ir_meta, binding, builder);
    if let Some(index) = index {
        if let Id::Constant(id) = index.id {
            offset = offset.wrapping_add(ir_meta.get_constant(id).value.get_index());
        } else {
            let index = util::cast(ir_meta, builder, index, TYPE_ID_UINT, Precision::High);
            address = builder.add(ir_meta, address, index);
        }
    }
    if offset != 0 {
        let offset = ir_meta.get_constant_uint_typed(offset, Precision::High);
        address = builder.add(ir_meta, address, offset);
    }

    let binding = ir_meta.get_constant_int_typed(binding as i32, Precision::High);
    let block = builder.index(ir_meta, buffers, binding);
    let counters = builder.struct_field(ir_meta, block, 0);
    builder.index(ir_meta, counters, address)
}
