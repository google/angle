// Copyright 2026 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//
// ESSL version, extension, layout qualifier, and helper preamble emission.

use crate::ir::*;
use crate::*;
use std::io::Write;

/// Compute the target ESSL version from `OutputLanguage`.
/// The IR backend always outputs at least ESSL 300.
pub fn output_shader_version(options: &compile::Options) -> i32 {
    let target = match options.output {
        compile::OutputLanguage::Essl320 => 320,
        compile::OutputLanguage::Essl310 => 310,
        compile::OutputLanguage::Essl300 => 300,
        _ => unreachable!("Internal error: Expected ESSL output in the ESSL generator"),
    };
    debug_assert!(options.shader_version <= target);
    target
}

/// Emit `#version` and `#extension` directives at the top of an ESSL shader.
pub fn emit_version_and_extensions(
    ir_meta: &IRMeta,
    options: &compile::Options,
    stats: &util::InterfaceVariableStatistics,
    out: &mut IrString,
) {
    let version = output_shader_version(options);
    writeln!(out, "#version {version} es").unwrap();

    let ext = &options.extensions;
    let is_vertex = ir_meta.get_shader_type() == ShaderType::Vertex;
    let uses_clip_cull = stats.has_clip_distance || stats.has_cull_distance;

    if ext.OVR_multiview || ext.OVR_multiview2 {
        if options.emulate_instanced_multiview {
            if is_vertex && options.select_viewport_layer_in_emulated_multiview {
                out.extend_from_slice(
                    b"#if defined(GL_ARB_shader_viewport_layer_array)
#extension GL_ARB_shader_viewport_layer_array : require
#elif defined(GL_NV_viewport_array2)
#extension GL_NV_viewport_array2 : require
#endif
",
                );
            }
        } else {
            let name = if ext.OVR_multiview2 { "GL_OVR_multiview2" } else { "GL_OVR_multiview" };
            writeln!(out, "#extension {name} : enable").unwrap();
        }
    }

    if ext.EXT_geometry_shader || ext.OES_geometry_shader {
        out.extend_from_slice(
            b"#ifdef GL_EXT_geometry_shader
#extension GL_EXT_geometry_shader : enable
#elif defined GL_OES_geometry_shader
#extension GL_OES_geometry_shader : enable
#endif
",
        );
    }

    let emit_clip_cull_distance = ext.EXT_clip_cull_distance || ext.ANGLE_clip_cull_distance;
    let emit_gpu_shader5 = ext.OES_gpu_shader5 || ext.EXT_gpu_shader5;
    let emit_shader_io_blocks =
        ext.EXT_shader_io_blocks || (emit_clip_cull_distance && uses_clip_cull);
    let emit_shader_framebuffer_fetch = ext.EXT_shader_framebuffer_fetch
        || (ext.ANGLE_shader_pixel_local_storage
            && matches!(
                options.pls_options.implementation,
                compile::PixelLocalStorageImpl::FramebufferFetch
            ));

    let extensions = [
        (ext.ANDROID_extension_pack_es31a, "GL_ANDROID_extension_pack_es31a"),
        (ext.APPLE_clip_distance, "GL_APPLE_clip_distance"),
        (ext.ARB_fragment_shader_interlock, "GL_ARB_fragment_shader_interlock"),
        (ext.ARB_texture_rectangle, "GL_ARB_texture_rectangle"),
        (ext.ARM_shader_framebuffer_fetch, "GL_ARM_shader_framebuffer_fetch"),
        (
            ext.ARM_shader_framebuffer_fetch_depth_stencil,
            "GL_ARM_shader_framebuffer_fetch_depth_stencil",
        ),
        (ext.EXT_YUV_target, "GL_EXT_YUV_target"),
        (ext.EXT_blend_func_extended, "GL_EXT_blend_func_extended"),
        (emit_clip_cull_distance, "GL_EXT_clip_cull_distance"),
        (ext.EXT_conservative_depth, "GL_EXT_conservative_depth"),
        (ext.EXT_draw_buffers, "GL_EXT_draw_buffers"),
        (ext.EXT_frag_depth, "GL_EXT_frag_depth"),
        (ext.EXT_fragment_shading_rate, "GL_EXT_fragment_shading_rate"),
        (ext.EXT_fragment_shading_rate_primitive, "GL_EXT_fragment_shading_rate_primitive"),
        (emit_gpu_shader5, "GL_EXT_gpu_shader5"),
        (ext.EXT_primitive_bounding_box, "GL_EXT_primitive_bounding_box"),
        (ext.EXT_separate_shader_objects, "GL_EXT_separate_shader_objects"),
        (emit_shader_framebuffer_fetch, "GL_EXT_shader_framebuffer_fetch"),
        (
            ext.EXT_shader_framebuffer_fetch_non_coherent,
            "GL_EXT_shader_framebuffer_fetch_non_coherent",
        ),
        (emit_shader_io_blocks, "GL_EXT_shader_io_blocks"),
        (
            ext.EXT_shader_non_constant_global_initializers,
            "GL_EXT_shader_non_constant_global_initializers",
        ),
        (ext.EXT_shader_texture_lod, "GL_EXT_shader_texture_lod"),
        (ext.EXT_shadow_samplers, "GL_EXT_shadow_samplers"),
        (ext.EXT_tessellation_shader, "GL_EXT_tessellation_shader"),
        (ext.EXT_texture_buffer, "GL_EXT_texture_buffer"),
        (ext.EXT_texture_cube_map_array, "GL_EXT_texture_cube_map_array"),
        (ext.EXT_texture_query_lod, "GL_EXT_texture_query_lod"),
        (ext.EXT_texture_shadow_lod, "GL_EXT_texture_shadow_lod"),
        (ext.INTEL_fragment_shader_ordering, "GL_INTEL_fragment_shader_ordering"),
        (ext.KHR_blend_equation_advanced, "GL_KHR_blend_equation_advanced"),
        (ext.NV_EGL_stream_consumer_external, "GL_NV_EGL_stream_consumer_external"),
        (ext.NV_fragment_shader_interlock, "GL_NV_fragment_shader_interlock"),
        (ext.NV_shader_noperspective_interpolation, "GL_NV_shader_noperspective_interpolation"),
        (ext.OES_EGL_image_external, "GL_OES_EGL_image_external"),
        (ext.OES_EGL_image_external_essl3, "GL_OES_EGL_image_external_essl3"),
        (emit_gpu_shader5, "GL_OES_gpu_shader5"),
        (ext.OES_primitive_bounding_box, "GL_OES_primitive_bounding_box"),
        (ext.OES_sample_variables, "GL_OES_sample_variables"),
        (ext.OES_shader_image_atomic, "GL_OES_shader_image_atomic"),
        (ext.OES_shader_io_blocks, "GL_OES_shader_io_blocks"),
        (ext.OES_shader_multisample_interpolation, "GL_OES_shader_multisample_interpolation"),
        (ext.OES_standard_derivatives, "GL_OES_standard_derivatives"),
        (ext.OES_tessellation_shader, "GL_OES_tessellation_shader"),
        (ext.OES_texture_3D, "GL_OES_texture_3D"),
        (ext.OES_texture_buffer, "GL_OES_texture_buffer"),
        (ext.OES_texture_cube_map_array, "GL_OES_texture_cube_map_array"),
        (
            ext.OES_texture_storage_multisample_2d_array || ext.ANGLE_texture_multisample,
            "GL_OES_texture_storage_multisample_2d_array",
        ),
    ];

    for (enabled, name) in extensions {
        if enabled {
            writeln!(out, "#extension {name} : enable").unwrap();
        }
    }
}
