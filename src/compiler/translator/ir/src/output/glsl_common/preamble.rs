// Copyright 2026 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//
// Stage layout qualifier and helper preamble emission shared by ESSL and GLSL.

use crate::ir::*;
use crate::*;
use std::io::Write;

fn emit_blend_equations(equations: &AdvancedBlendEquations, out: &mut IrString) {
    if equations.all() {
        out.extend_from_slice(b"layout(blend_support_all_equations) out;\n");
        return;
    }
    let flags = [
        (equations.multiply, "blend_support_multiply"),
        (equations.screen, "blend_support_screen"),
        (equations.overlay, "blend_support_overlay"),
        (equations.darken, "blend_support_darken"),
        (equations.lighten, "blend_support_lighten"),
        (equations.colordodge, "blend_support_colordodge"),
        (equations.colorburn, "blend_support_colorburn"),
        (equations.hardlight, "blend_support_hardlight"),
        (equations.softlight, "blend_support_softlight"),
        (equations.difference, "blend_support_difference"),
        (equations.exclusion, "blend_support_exclusion"),
        (equations.hsl_hue, "blend_support_hsl_hue"),
        (equations.hsl_saturation, "blend_support_hsl_saturation"),
        (equations.hsl_color, "blend_support_hsl_color"),
        (equations.hsl_luminosity, "blend_support_hsl_luminosity"),
    ];
    let list: Vec<&str> = flags.iter().filter_map(|&(on, name)| on.then_some(name)).collect();
    if !list.is_empty() {
        writeln!(out, "layout({}) out;", list.join(", ")).unwrap();
    }
}

fn gs_primitive_str(primitive: GeometryPrimitive) -> Option<&'static str> {
    match primitive {
        GeometryPrimitive::Undefined => None,
        GeometryPrimitive::Points => Some("points"),
        GeometryPrimitive::Lines => Some("lines"),
        GeometryPrimitive::LinesAdjacency => Some("lines_adjacency"),
        GeometryPrimitive::Triangles => Some("triangles"),
        GeometryPrimitive::TrianglesAdjacency => Some("triangles_adjacency"),
        GeometryPrimitive::LineStrip => Some("line_strip"),
        GeometryPrimitive::TriangleStrip => Some("triangle_strip"),
    }
}

/// Emit stage-specific global `layout(...)` qualifiers.
pub fn emit_shader_layout_qualifiers(
    ir_meta: &IRMeta,
    options: &compile::Options,
    out: &mut IrString,
) {
    match ir_meta.get_shader_type() {
        ShaderType::Fragment => {
            if ir_meta.get_early_fragment_tests() {
                out.extend_from_slice(b"layout(early_fragment_tests) in;\n");
            }
            emit_blend_equations(ir_meta.get_advanced_blend_equations(), out);
        }
        ShaderType::Compute => {
            let s = ir_meta.get_compute_local_size();
            writeln!(
                out,
                "layout(local_size_x={}, local_size_y={}, local_size_z={}) in;",
                s[0], s[1], s[2]
            )
            .unwrap();
        }
        ShaderType::Geometry => {
            let mut in_quals = Vec::new();
            if let Some(p) = gs_primitive_str(ir_meta.get_gs_primitive_in()) {
                in_quals.push(p.to_string());
            }
            if ir_meta.get_gs_invocations() > 1 {
                in_quals.push(format!("invocations = {}", ir_meta.get_gs_invocations()));
            }
            if !in_quals.is_empty() {
                writeln!(out, "layout({}) in;", in_quals.join(", ")).unwrap();
            }

            let mut out_quals = Vec::new();
            if let Some(p) = gs_primitive_str(ir_meta.get_gs_primitive_out()) {
                out_quals.push(p.to_string());
            }
            if let Some(max_vertices) = ir_meta.get_gs_max_vertices() {
                out_quals.push(format!("max_vertices = {max_vertices}"));
            }
            if !out_quals.is_empty() {
                writeln!(out, "layout({}) out;", out_quals.join(", ")).unwrap();
            }
        }
        ShaderType::TessellationControl => {
            if ir_meta.get_tcs_vertices() > 0 {
                writeln!(out, "layout(vertices = {}) out;", ir_meta.get_tcs_vertices()).unwrap();
            }
        }
        ShaderType::TessellationEvaluation => {
            let mut quals = Vec::new();
            match ir_meta.get_tes_primitive() {
                TessellationPrimitive::Undefined => return,
                TessellationPrimitive::Triangles => quals.push("triangles"),
                TessellationPrimitive::Quads => quals.push("quads"),
                TessellationPrimitive::Isolines => quals.push("isolines"),
            }
            match ir_meta.get_tes_vertex_spacing() {
                TessellationSpacing::Undefined => (),
                TessellationSpacing::EqualSpacing => quals.push("equal_spacing"),
                TessellationSpacing::FractionalEvenSpacing => quals.push("fractional_even_spacing"),
                TessellationSpacing::FractionalOddSpacing => quals.push("fractional_odd_spacing"),
            }
            match ir_meta.get_tes_ordering() {
                TessellationOrdering::Undefined => (),
                TessellationOrdering::Cw => quals.push("cw"),
                TessellationOrdering::Ccw => quals.push("ccw"),
            }
            if ir_meta.get_tes_point_mode() {
                quals.push("point_mode");
            }
            writeln!(out, "layout({}) in;", quals.join(", ")).unwrap();
        }
        ShaderType::Vertex => {
            let ext = &options.extensions;
            if (ext.OVR_multiview || ext.OVR_multiview2)
                && !options.emulate_instanced_multiview
                && ir_meta.get_num_views() > 0
            {
                writeln!(out, "layout(num_views={}) in;", ir_meta.get_num_views()).unwrap();
            }
        }
    }
}

/// Emit `atan_emu` helper functions for `emulate_atan2_float_function`.
/// `dim_mask` has bit `(dim - 1)` set for each vector width 1..=4 that was used.
pub fn emit_atan2_emulation(shader_type: ShaderType, dim_mask: u8, out: &mut IrString) {
    debug_assert_eq!(dim_mask & !0x0f, 0);
    if dim_mask == 0 {
        return;
    }
    if shader_type == ShaderType::Fragment {
        out.extend_from_slice(
            b"#if defined(GL_FRAGMENT_PRECISION_HIGH)
#define emu_precision highp
#else
#define emu_precision mediump
#endif
",
        );
    } else {
        out.extend_from_slice(b"#define emu_precision highp\n");
    }
    out.extend_from_slice(
        b"emu_precision float atan_emu(emu_precision float y, emu_precision float x) {
  if (x > 0.0) return atan(y / x);
  else if (x < 0.0 && y >= 0.0) return atan(y / x) + 3.14159265;
  else if (x < 0.0 && y < 0.0) return atan(y / x) - 3.14159265;
  else return 1.57079632 * sign(y);
}
",
    );
    if (dim_mask & (1 << 1)) != 0 {
        out.extend_from_slice(
            b"emu_precision vec2 atan_emu(emu_precision vec2 y, emu_precision vec2 x) {
  return vec2(atan_emu(y[0], x[0]), atan_emu(y[1], x[1]));
}
",
        );
    }
    if (dim_mask & (1 << 2)) != 0 {
        out.extend_from_slice(
            b"emu_precision vec3 atan_emu(emu_precision vec3 y, emu_precision vec3 x) {
  return vec3(atan_emu(y[0], x[0]), atan_emu(y[1], x[1]), atan_emu(y[2], x[2]));
}
",
        );
    }
    if (dim_mask & (1 << 3)) != 0 {
        out.extend_from_slice(
            b"emu_precision vec4 atan_emu(emu_precision vec4 y, emu_precision vec4 x) {
  return vec4(atan_emu(y[0], x[0]), atan_emu(y[1], x[1]), atan_emu(y[2], x[2]), atan_emu(y[3], \
             x[3]));
}
",
        );
    }
    out.extend_from_slice(b"#undef emu_precision\n");
}
