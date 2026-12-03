// Copyright 2026 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//
// WGSL does not support arrays of textures or samplers.  Split every global 1-D sampler array
// (multi-dimensional sampler arrays, including arrays extracted from structs, are flattened to 1-D
// beforehand by `transform::rewrite_array_of_array_of_opaque_uniforms`) into individual scalar
// sampler uniform globals named `ANGLE_array_<index>_<base_name>`.
//
// Every constant-index `AccessArrayElement` is replaced directly with the corresponding scalar
// element variable (clamped to `[0, count - 1]`).

use crate::ir::*;
use crate::*;
use std::collections::HashMap;

pub fn run(ir: &mut IR) {
    let array_elements = split_sampler_arrays(&mut ir.meta);
    if array_elements.is_empty() {
        return;
    }

    replace_sampler_array_accesses(ir, &array_elements);
}

// Splits every global 1-D sampler array into individual scalar uniform globals, prunes the
// replaced array variables, and returns a map from each array variable to its element variables.
fn split_sampler_arrays(ir_meta: &mut IRMeta) -> HashMap<VariableId, Vec<TypedId>> {
    let mut array_elements: HashMap<VariableId, Vec<TypedId>> = HashMap::new();

    for var_id in ir_meta.all_global_variables().clone() {
        let var = ir_meta.get_variable(var_id);
        let pointee_type_id = ir_meta.get_pointee_type(var.type_id);
        let Type::Array(element_type_id, count) = *ir_meta.get_type(pointee_type_id) else {
            continue;
        };
        if !ir_meta.get_type(element_type_id).is_sampled_image() {
            continue;
        }

        let base_name = var.name.name;
        let base_suffix = var.name.suffix.clone();
        let precision = var.precision;
        let precise = var.precise;
        let base_decorations = var.decorations.clone();

        let mut elements = Vec::with_capacity(count as usize);
        for element_index in 0..count {
            let index = element_index.to_string();
            let suffix = if let Some(base_suffix) = &base_suffix {
                [index.as_bytes(), b"_", base_name, b"_", base_suffix].concat()
            } else {
                [index.as_bytes(), b"_", base_name].concat()
            };
            let elem_name = Name::new_exact_with_suffix(b"ANGLE_array", suffix);
            let (_, elem_typed_id) = ir_meta.declare_variable(
                elem_name,
                element_type_id,
                precision,
                precise,
                base_decorations.clone(),
                None,
                None,
                VariableScope::Global,
            );
            elements.push(elem_typed_id);
        }

        array_elements.insert(var_id, elements);
    }

    if !array_elements.is_empty() {
        ir_meta.prune_global_variables(|var_id, _| !array_elements.contains_key(&var_id));
    }

    array_elements
}

fn replace_sampler_array_accesses(ir: &mut IR, array_elements: &HashMap<VariableId, Vec<TypedId>>) {
    let mut state = (&mut ir.meta, array_elements);
    traverser::transformer::for_each_instruction(
        &mut state,
        &mut ir.function_entries,
        &|(ir_meta, array_elements), instruction| {
            let (opcode, result) = instruction.get_op_and_result(ir_meta);
            if let OpCode::AccessArrayElement(pointer, index) = *opcode
                && let Id::Variable(var_id) = pointer.id
                && let Some(elements) = array_elements.get(&var_id)
            {
                replace_sampler_array_access(ir_meta, result.unwrap(), index, elements)
            } else {
                traverser::Transforms::new()
            }
        },
    );
}

fn replace_sampler_array_access(
    ir_meta: &mut IRMeta,
    result: TypedRegisterId,
    index: TypedId,
    elements: &[TypedId],
) -> traverser::Transforms {
    let mut builder = instruction::Builder::<traverser::Transforms>::new();

    if let Id::Constant(const_id) = index.id {
        let raw_index = match ir_meta.get_constant(const_id).value {
            ConstantValue::Int(i) => i.max(0) as usize,
            ConstantValue::Uint(u) => u as usize,
            _ => panic!("Internal error: Constant sampler array index must be an integer"),
        };
        let elem = elements[raw_index.min(elements.len() - 1)];
        builder.alias_result(ir_meta, result, elem);
    } else {
        unimplemented!("Internal error: Dynamic indexing of sampler arrays is not supported yet");
    }

    builder.finish()
}
