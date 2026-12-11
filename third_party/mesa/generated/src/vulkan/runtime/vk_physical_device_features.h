
/* Copyright © 2021 Intel Corporation
 *
 * Permission is hereby granted, free of charge, to any person obtaining a
 * copy of this software and associated documentation files (the "Software"),
 * to deal in the Software without restriction, including without limitation
 * the rights to use, copy, modify, merge, publish, distribute, sublicense,
 * and/or sell copies of the Software, and to permit persons to whom the
 * Software is furnished to do so, subject to the following conditions:
 *
 * The above copyright notice and this permission notice (including the next
 * paragraph) shall be included in all copies or substantial portions of the
 * Software.
 *
 * THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
 * IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
 * FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT.  IN NO EVENT SHALL
 * THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
 * LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
 * FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS
 * IN THE SOFTWARE.
 */

/* This file generated from vk_physical_device_features_gen.py, don't edit directly. */
#ifndef VK_FEATURES_H
#define VK_FEATURES_H

#include <stdbool.h>

#ifdef __cplusplus
extern "C" {
#endif

struct vk_features {
   /* VK_BASE_VERSION_1_0 */
   bool robustBufferAccess;
   bool fullDrawIndexUint32;
   bool imageCubeArray;
   bool independentBlend;
   bool geometryShader;
   bool tessellationShader;
   bool sampleRateShading;
   bool dualSrcBlend;
   bool logicOp;
   bool multiDrawIndirect;
   bool drawIndirectFirstInstance;
   bool depthClamp;
   bool depthBiasClamp;
   bool fillModeNonSolid;
   bool depthBounds;
   bool wideLines;
   bool largePoints;
   bool alphaToOne;
   bool multiViewport;
   bool samplerAnisotropy;
   bool textureCompressionETC2;
   bool textureCompressionASTC_LDR;
   bool textureCompressionBC;
   bool occlusionQueryPrecise;
   bool pipelineStatisticsQuery;
   bool vertexPipelineStoresAndAtomics;
   bool fragmentStoresAndAtomics;
   bool shaderTessellationAndGeometryPointSize;
   bool shaderImageGatherExtended;
   bool shaderStorageImageExtendedFormats;
   bool shaderStorageImageMultisample;
   bool shaderStorageImageReadWithoutFormat;
   bool shaderStorageImageWriteWithoutFormat;
   bool shaderUniformBufferArrayDynamicIndexing;
   bool shaderSampledImageArrayDynamicIndexing;
   bool shaderStorageBufferArrayDynamicIndexing;
   bool shaderStorageImageArrayDynamicIndexing;
   bool shaderClipDistance;
   bool shaderCullDistance;
   bool shaderFloat64;
   bool shaderInt64;
   bool shaderInt16;
   bool shaderResourceResidency;
   bool shaderResourceMinLod;
   bool sparseBinding;
   bool sparseResidencyBuffer;
   bool sparseResidencyImage2D;
   bool sparseResidencyImage3D;
   bool sparseResidency2Samples;
   bool sparseResidency4Samples;
   bool sparseResidency8Samples;
   bool sparseResidency16Samples;
   bool sparseResidencyAliased;
   bool variableMultisampleRate;
   bool inheritedQueries;

   /* VK_VERSION_1_1 */
   bool storageBuffer16BitAccess;
   bool uniformAndStorageBuffer16BitAccess;
   bool storagePushConstant16;
   bool storageInputOutput16;
   bool multiview;
   bool multiviewGeometryShader;
   bool multiviewTessellationShader;
   bool variablePointersStorageBuffer;
   bool variablePointers;
   bool protectedMemory;
   bool samplerYcbcrConversion;
   bool shaderDrawParameters;

   /* VK_VERSION_1_2 */
   bool samplerMirrorClampToEdge;
   bool drawIndirectCount;
   bool storageBuffer8BitAccess;
   bool uniformAndStorageBuffer8BitAccess;
   bool storagePushConstant8;
   bool shaderBufferInt64Atomics;
   bool shaderSharedInt64Atomics;
   bool shaderFloat16;
   bool shaderInt8;
   bool descriptorIndexing;
   bool shaderInputAttachmentArrayDynamicIndexing;
   bool shaderUniformTexelBufferArrayDynamicIndexing;
   bool shaderStorageTexelBufferArrayDynamicIndexing;
   bool shaderUniformBufferArrayNonUniformIndexing;
   bool shaderSampledImageArrayNonUniformIndexing;
   bool shaderStorageBufferArrayNonUniformIndexing;
   bool shaderStorageImageArrayNonUniformIndexing;
   bool shaderInputAttachmentArrayNonUniformIndexing;
   bool shaderUniformTexelBufferArrayNonUniformIndexing;
   bool shaderStorageTexelBufferArrayNonUniformIndexing;
   bool descriptorBindingUniformBufferUpdateAfterBind;
   bool descriptorBindingSampledImageUpdateAfterBind;
   bool descriptorBindingStorageImageUpdateAfterBind;
   bool descriptorBindingStorageBufferUpdateAfterBind;
   bool descriptorBindingUniformTexelBufferUpdateAfterBind;
   bool descriptorBindingStorageTexelBufferUpdateAfterBind;
   bool descriptorBindingUpdateUnusedWhilePending;
   bool descriptorBindingPartiallyBound;
   bool descriptorBindingVariableDescriptorCount;
   bool runtimeDescriptorArray;
   bool samplerFilterMinmax;
   bool scalarBlockLayout;
   bool imagelessFramebuffer;
   bool uniformBufferStandardLayout;
   bool shaderSubgroupExtendedTypes;
   bool separateDepthStencilLayouts;
   bool hostQueryReset;
   bool timelineSemaphore;
   bool bufferDeviceAddress;
   bool bufferDeviceAddressCaptureReplay;
   bool bufferDeviceAddressMultiDevice;
   bool vulkanMemoryModel;
   bool vulkanMemoryModelDeviceScope;
   bool vulkanMemoryModelAvailabilityVisibilityChains;
   bool shaderOutputViewportIndex;
   bool shaderOutputLayer;
   bool subgroupBroadcastDynamicId;

   /* VK_VERSION_1_3 */
   bool robustImageAccess;
   bool inlineUniformBlock;
   bool descriptorBindingInlineUniformBlockUpdateAfterBind;
   bool pipelineCreationCacheControl;
   bool privateData;
   bool shaderDemoteToHelperInvocation;
   bool shaderTerminateInvocation;
   bool subgroupSizeControl;
   bool computeFullSubgroups;
   bool synchronization2;
   bool textureCompressionASTC_HDR;
   bool shaderZeroInitializeWorkgroupMemory;
   bool dynamicRendering;
   bool shaderIntegerDotProduct;
   bool maintenance4;

   /* VK_VERSION_1_4 */
   bool globalPriorityQuery;
   bool shaderSubgroupRotate;
   bool shaderSubgroupRotateClustered;
   bool shaderFloatControls2;
   bool shaderExpectAssume;
   bool rectangularLines;
   bool bresenhamLines;
   bool smoothLines;
   bool stippledRectangularLines;
   bool stippledBresenhamLines;
   bool stippledSmoothLines;
   bool vertexAttributeInstanceRateDivisor;
   bool vertexAttributeInstanceRateZeroDivisor;
   bool indexTypeUint8;
   bool dynamicRenderingLocalRead;
   bool maintenance5;
   bool maintenance6;
   bool pipelineProtectedAccess;
   bool pipelineRobustness;
   bool hostImageCopy;
   bool pushDescriptor;

   /* VK_KHR_acceleration_structure */
   bool accelerationStructure;
   bool accelerationStructureCaptureReplay;
   bool accelerationStructureIndirectBuild;
   bool accelerationStructureHostCommands;
   bool descriptorBindingAccelerationStructureUpdateAfterBind;

   /* VK_KHR_compute_shader_derivatives */
   bool computeDerivativeGroupQuads;
   bool computeDerivativeGroupLinear;

   /* VK_KHR_cooperative_matrix */
   bool cooperativeMatrix;
   bool cooperativeMatrixRobustBufferAccess;

   /* VK_KHR_copy_memory_indirect */
   bool indirectMemoryCopy;
   bool indirectMemoryToImageCopy;

   /* VK_KHR_depth_clamp_zero_one */
   bool depthClampZeroOne;

   /* VK_KHR_device_address_commands */
   bool deviceAddressCommands;

   /* VK_KHR_device_fault */
   bool deviceFault;
   bool deviceFaultVendorBinary;
   bool deviceFaultReportMasked;
   bool deviceFaultDeviceLostOnMasked;

   /* VK_KHR_extended_flags */
   bool extendedFlags;

   /* VK_KHR_fragment_shader_barycentric */
   bool fragmentShaderBarycentric;

   /* VK_KHR_fragment_shading_rate */
   bool pipelineFragmentShadingRate;
   bool primitiveFragmentShadingRate;
   bool attachmentFragmentShadingRate;

   /* VK_KHR_internally_synchronized_queues */
   bool internallySynchronizedQueues;

   /* VK_KHR_maintenance7 */
   bool maintenance7;

   /* VK_KHR_maintenance8 */
   bool maintenance8;

   /* VK_KHR_maintenance9 */
   bool maintenance9;

   /* VK_KHR_maintenance10 */
   bool maintenance10;

   /* VK_KHR_maintenance11 */
   bool maintenance11;

   /* VK_KHR_maintenance12 */
   bool maintenance12;

   /* VK_KHR_opacity_micromap */
   bool micromap;

   /* VK_KHR_performance_query */
   bool performanceCounterQueryPools;
   bool performanceCounterMultipleQueryPools;

   /* VK_KHR_pipeline_binary */
   bool pipelineBinaries;

   /* VK_KHR_pipeline_executable_properties */
   bool pipelineExecutableInfo;

   /* VK_KHR_pipeline_library_group_handles */
   bool pipelineLibraryGroupHandles;

   /* VK_KHR_present_id */
   bool presentId;

   /* VK_KHR_present_id2 */
   bool presentId2;

   /* VK_KHR_present_mode_fifo_latest_ready */
   bool presentModeFifoLatestReady;

   /* VK_KHR_present_wait */
   bool presentWait;

   /* VK_KHR_present_wait2 */
   bool presentWait2;

   /* VK_KHR_ray_query */
   bool rayQuery;

   /* VK_KHR_ray_tracing_maintenance1 */
   bool rayTracingMaintenance1;
   bool rayTracingPipelineTraceRaysIndirect2;

   /* VK_KHR_ray_tracing_pipeline */
   bool rayTracingPipeline;
   bool rayTracingPipelineShaderGroupHandleCaptureReplay;
   bool rayTracingPipelineShaderGroupHandleCaptureReplayMixed;
   bool rayTracingPipelineTraceRaysIndirect;
   bool rayTraversalPrimitiveCulling;

   /* VK_KHR_ray_tracing_position_fetch */
   bool rayTracingPositionFetch;

   /* VK_KHR_robustness2 */
   bool robustBufferAccess2;
   bool robustImageAccess2;
   bool nullDescriptor;

   /* VK_KHR_shader_abort */
   bool shaderAbort;

   /* VK_KHR_shader_bfloat16 */
   bool shaderBFloat16Type;
   bool shaderBFloat16DotProduct;
   bool shaderBFloat16CooperativeMatrix;

   /* VK_KHR_shader_clock */
   bool shaderSubgroupClock;
   bool shaderDeviceClock;

   /* VK_KHR_shader_constant_data */
   bool shaderConstantData;

   /* VK_KHR_shader_fma */
   bool shaderFmaFloat16;
   bool shaderFmaFloat32;
   bool shaderFmaFloat64;

   /* VK_KHR_shader_maximal_reconvergence */
   bool shaderMaximalReconvergence;

   /* VK_KHR_shader_quad_control */
   bool shaderQuadControl;

   /* VK_KHR_shader_relaxed_extended_instruction */
   bool shaderRelaxedExtendedInstruction;

   /* VK_KHR_shader_subgroup_uniform_control_flow */
   bool shaderSubgroupUniformControlFlow;

   /* VK_KHR_shader_untyped_pointers */
   bool shaderUntypedPointers;

   /* VK_KHR_swapchain_maintenance1 */
   bool swapchainMaintenance1;

   /* VK_KHR_unified_image_layouts */
   bool unifiedImageLayouts;
   bool unifiedImageLayoutsVideo;

   /* VK_KHR_video_decode_vp9 */
   bool videoDecodeVP9;

   /* VK_KHR_video_encode_av1 */
   bool videoEncodeAV1;

   /* VK_KHR_video_encode_feedback2 */
   bool videoEncodeFeedback2;

   /* VK_KHR_video_encode_intra_refresh */
   bool videoEncodeIntraRefresh;

   /* VK_KHR_video_encode_quantization_map */
   bool videoEncodeQuantizationMap;

   /* VK_KHR_video_maintenance1 */
   bool videoMaintenance1;

   /* VK_KHR_video_maintenance2 */
   bool videoMaintenance2;

   /* VK_KHR_workgroup_memory_explicit_layout */
   bool workgroupMemoryExplicitLayout;
   bool workgroupMemoryExplicitLayoutScalarBlockLayout;
   bool workgroupMemoryExplicitLayout8BitAccess;
   bool workgroupMemoryExplicitLayout16BitAccess;

   /* VK_EXT_4444_formats */
   bool formatA4R4G4B4;
   bool formatA4B4G4R4;

   /* VK_EXT_astc_decode_mode */
   bool decodeModeSharedExponent;

   /* VK_EXT_attachment_feedback_loop_dynamic_state */
   bool attachmentFeedbackLoopDynamicState;

   /* VK_EXT_attachment_feedback_loop_layout */
   bool attachmentFeedbackLoopLayout;

   /* VK_EXT_blend_operation_advanced */
   bool advancedBlendCoherentOperations;

   /* VK_EXT_border_color_swizzle */
   bool borderColorSwizzle;
   bool borderColorSwizzleFromImage;

   /* VK_EXT_buffer_device_address */
   /* bufferDeviceAddress was promoted in VK_VERSION_1_2 */
   bool bufferDeviceAddressCaptureReplayEXT;
   /* bufferDeviceAddressMultiDevice was promoted in VK_VERSION_1_2 */

   /* VK_EXT_color_write_enable */
   bool colorWriteEnable;

   /* VK_EXT_conditional_rendering */
   bool conditionalRendering;
   bool inheritedConditionalRendering;

   /* VK_EXT_cooperative_matrix_maintenance1 */
   bool cooperativeMatrixProperties2;
   bool cooperativeMatrixReductions;
   bool cooperativeMatrixConversions;
   bool cooperativeMatrixPerElementOperations;
   bool cooperativeMatrixGetCoordinate;

   /* VK_EXT_cooperative_vector */
   bool cooperativeVector;
   bool cooperativeVectorTraining;
   bool cooperativeVectorRobustBufferAccess;

   /* VK_EXT_custom_border_color */
   bool customBorderColors;
   bool customBorderColorWithoutFormat;

   /* VK_EXT_custom_resolve */
   bool customResolve;

   /* VK_EXT_depth_bias_control */
   bool depthBiasControl;
   bool leastRepresentableValueForceUnormRepresentation;
   bool floatRepresentation;
   bool depthBiasExact;

   /* VK_EXT_depth_clamp_control */
   bool depthClampControl;

   /* VK_EXT_depth_clip_control */
   bool depthClipControl;

   /* VK_EXT_depth_clip_enable */
   bool depthClipEnable;

   /* VK_EXT_descriptor_buffer */
   bool descriptorBuffer;
   bool descriptorBufferCaptureReplay;
   bool descriptorBufferImageLayoutIgnored;
   bool descriptorBufferPushDescriptors;

   /* VK_EXT_descriptor_heap */
   bool descriptorHeap;
   bool descriptorHeapCaptureReplay;

   /* VK_EXT_device_address_binding_report */
   bool reportAddressBinding;

   /* VK_EXT_device_fault */
   bool deviceFaultEXT;
   bool deviceFaultVendorBinaryEXT;

   /* VK_EXT_device_generated_commands */
   bool deviceGeneratedCommands;
   bool dynamicGeneratedPipelineLayout;

   /* VK_EXT_device_memory_report */
   bool deviceMemoryReport;

   /* VK_EXT_dynamic_rendering_unused_attachments */
   bool dynamicRenderingUnusedAttachments;

   /* VK_EXT_extended_dynamic_state */
   bool extendedDynamicState;

   /* VK_EXT_extended_dynamic_state2 */
   bool extendedDynamicState2;
   bool extendedDynamicState2LogicOp;
   bool extendedDynamicState2PatchControlPoints;

   /* VK_EXT_extended_dynamic_state3 */
   bool extendedDynamicState3TessellationDomainOrigin;
   bool extendedDynamicState3DepthClampEnable;
   bool extendedDynamicState3PolygonMode;
   bool extendedDynamicState3RasterizationSamples;
   bool extendedDynamicState3SampleMask;
   bool extendedDynamicState3AlphaToCoverageEnable;
   bool extendedDynamicState3AlphaToOneEnable;
   bool extendedDynamicState3LogicOpEnable;
   bool extendedDynamicState3ColorBlendEnable;
   bool extendedDynamicState3ColorBlendEquation;
   bool extendedDynamicState3ColorWriteMask;
   bool extendedDynamicState3RasterizationStream;
   bool extendedDynamicState3ConservativeRasterizationMode;
   bool extendedDynamicState3ExtraPrimitiveOverestimationSize;
   bool extendedDynamicState3DepthClipEnable;
   bool extendedDynamicState3SampleLocationsEnable;
   bool extendedDynamicState3ColorBlendAdvanced;
   bool extendedDynamicState3ProvokingVertexMode;
   bool extendedDynamicState3LineRasterizationMode;
   bool extendedDynamicState3LineStippleEnable;
   bool extendedDynamicState3DepthClipNegativeOneToOne;
   bool extendedDynamicState3ViewportWScalingEnable;
   bool extendedDynamicState3ViewportSwizzle;
   bool extendedDynamicState3CoverageToColorEnable;
   bool extendedDynamicState3CoverageToColorLocation;
   bool extendedDynamicState3CoverageModulationMode;
   bool extendedDynamicState3CoverageModulationTableEnable;
   bool extendedDynamicState3CoverageModulationTable;
   bool extendedDynamicState3CoverageReductionMode;
   bool extendedDynamicState3RepresentativeFragmentTestEnable;
   bool extendedDynamicState3ShadingRateImageEnable;

   /* VK_EXT_external_semaphore_drm_syncobj */
   bool externalSemaphoreDrmSyncobj;

   /* VK_EXT_fragment_density_map */
   bool fragmentDensityMap;
   bool fragmentDensityMapDynamic;
   bool fragmentDensityMapNonSubsampledImages;

   /* VK_EXT_fragment_density_map2 */
   bool fragmentDensityMapDeferred;

   /* VK_EXT_fragment_density_map_offset */
   bool fragmentDensityMapOffset;

   /* VK_EXT_fragment_shader_interlock */
   bool fragmentShaderSampleInterlock;
   bool fragmentShaderPixelInterlock;
   bool fragmentShaderShadingRateInterlock;

   /* VK_EXT_frame_boundary */
   bool frameBoundary;

   /* VK_EXT_graphics_pipeline_library */
   bool graphicsPipelineLibrary;

   /* VK_EXT_image_2d_view_of_3d */
   bool image2DViewOf3D;
   bool sampler2DViewOf3D;

   /* VK_EXT_image_compression_control */
   bool imageCompressionControl;

   /* VK_EXT_image_compression_control_swapchain */
   bool imageCompressionControlSwapchain;

   /* VK_EXT_image_sliced_view_of_3d */
   bool imageSlicedViewOf3D;

   /* VK_EXT_image_tiling_control */
   bool imageTilingControl;

   /* VK_EXT_image_view_min_lod */
   bool minLod;

   /* VK_EXT_legacy_dithering */
   bool legacyDithering;

   /* VK_EXT_legacy_vertex_attributes */
   bool legacyVertexAttributes;

   /* VK_EXT_map_memory_placed */
   bool memoryMapPlaced;
   bool memoryMapRangePlaced;
   bool memoryUnmapReserve;

   /* VK_EXT_memory_decompression */
   bool memoryDecompression;

   /* VK_EXT_memory_priority */
   bool memoryPriority;

   /* VK_EXT_mesh_shader */
   bool taskShader;
   bool meshShader;
   bool multiviewMeshShader;
   bool primitiveFragmentShadingRateMeshShader;
   bool meshShaderQueries;

   /* VK_EXT_multi_draw */
   bool multiDraw;

   /* VK_EXT_multisampled_render_to_single_sampled */
   bool multisampledRenderToSingleSampled;

   /* VK_EXT_multisampled_render_to_swapchain */
   bool multisampledRenderToSwapchain;

   /* VK_EXT_mutable_descriptor_type */
   bool mutableDescriptorType;

   /* VK_EXT_nested_command_buffer */
   bool nestedCommandBuffer;
   bool nestedCommandBufferRendering;
   bool nestedCommandBufferSimultaneousUse;

   /* VK_EXT_non_seamless_cube_map */
   bool nonSeamlessCubeMap;

   /* VK_EXT_opacity_micromap */
   bool micromapEXT;
   bool micromapCaptureReplay;
   bool micromapHostCommands;

   /* VK_EXT_pageable_device_local_memory */
   bool pageableDeviceLocalMemory;

   /* VK_EXT_pipeline_properties */
   bool pipelinePropertiesIdentifier;

   /* VK_EXT_present_timing */
   bool presentTiming;
   bool presentAtAbsoluteTime;
   bool presentAtRelativeTime;

   /* VK_EXT_primitive_restart_index */
   bool primitiveRestartIndex;

   /* VK_EXT_primitive_topology_list_restart */
   bool primitiveTopologyListRestart;
   bool primitiveTopologyPatchListRestart;

   /* VK_EXT_primitives_generated_query */
   bool primitivesGeneratedQuery;
   bool primitivesGeneratedQueryWithRasterizerDiscard;
   bool primitivesGeneratedQueryWithNonZeroStreams;

   /* VK_EXT_provoking_vertex */
   bool provokingVertexLast;
   bool transformFeedbackPreservesProvokingVertex;

   /* VK_EXT_rasterization_order_attachment_access */
   bool rasterizationOrderColorAttachmentAccess;
   bool rasterizationOrderDepthAttachmentAccess;
   bool rasterizationOrderStencilAttachmentAccess;

   /* VK_EXT_ray_tracing_invocation_reorder */
   bool rayTracingInvocationReorder;

   /* VK_EXT_rgba10x6_formats */
   bool formatRgba10x6WithoutYCbCrSampler;

   /* VK_EXT_shader_64bit_indexing */
   bool shader64BitIndexing;

   /* VK_EXT_shader_atomic_float */
   bool shaderBufferFloat32Atomics;
   bool shaderBufferFloat32AtomicAdd;
   bool shaderBufferFloat64Atomics;
   bool shaderBufferFloat64AtomicAdd;
   bool shaderSharedFloat32Atomics;
   bool shaderSharedFloat32AtomicAdd;
   bool shaderSharedFloat64Atomics;
   bool shaderSharedFloat64AtomicAdd;
   bool shaderImageFloat32Atomics;
   bool shaderImageFloat32AtomicAdd;
   bool sparseImageFloat32Atomics;
   bool sparseImageFloat32AtomicAdd;

   /* VK_EXT_shader_atomic_float2 */
   bool shaderBufferFloat16Atomics;
   bool shaderBufferFloat16AtomicAdd;
   bool shaderBufferFloat16AtomicMinMax;
   bool shaderBufferFloat32AtomicMinMax;
   bool shaderBufferFloat64AtomicMinMax;
   bool shaderSharedFloat16Atomics;
   bool shaderSharedFloat16AtomicAdd;
   bool shaderSharedFloat16AtomicMinMax;
   bool shaderSharedFloat32AtomicMinMax;
   bool shaderSharedFloat64AtomicMinMax;
   bool shaderImageFloat32AtomicMinMax;
   bool sparseImageFloat32AtomicMinMax;

   /* VK_EXT_shader_early_and_late_fragment_tests */
   bool shaderEarlyAndLateFragmentTests;

   /* VK_EXT_shader_float8 */
   bool shaderFloat8;
   bool shaderFloat8CooperativeMatrix;

   /* VK_EXT_shader_image_atomic_int64 */
   bool shaderImageInt64Atomics;
   bool sparseImageInt64Atomics;

   /* VK_EXT_shader_long_vector */
   bool longVector;

   /* VK_EXT_shader_module_identifier */
   bool shaderModuleIdentifier;

   /* VK_EXT_shader_object */
   bool shaderObject;

   /* VK_EXT_shader_ocp_microscaling_types */
   bool shaderFloat4;
   bool shaderFloat6;
   bool shaderFloat8UnsignedE8M0;
   bool shaderMXInt8;

   /* VK_EXT_shader_replicated_composites */
   bool shaderReplicatedComposites;

   /* VK_EXT_shader_split_barrier */
   bool shaderSplitBarrier;

   /* VK_EXT_shader_subgroup_partitioned */
   bool shaderSubgroupPartitioned;

   /* VK_EXT_shader_tile_image */
   bool shaderTileImageColorReadAccess;
   bool shaderTileImageDepthReadAccess;
   bool shaderTileImageStencilReadAccess;

   /* VK_EXT_shader_uniform_buffer_unsized_array */
   bool shaderUniformBufferUnsizedArray;

   /* VK_EXT_subpass_merge_feedback */
   bool subpassMergeFeedback;

   /* VK_EXT_texel_buffer_alignment */
   bool texelBufferAlignment;

   /* VK_EXT_texture_compression_astc_3d */
   bool textureCompressionASTC_3D;

   /* VK_EXT_transform_feedback */
   bool transformFeedback;
   bool geometryStreams;

   /* VK_EXT_vertex_address_binding_unrestricted */
   bool vertexAddressBindingUnrestricted;

   /* VK_EXT_vertex_attribute_robustness */
   bool vertexAttributeRobustness;

   /* VK_EXT_vertex_input_dynamic_state */
   bool vertexInputDynamicState;

   /* VK_EXT_ycbcr_2plane_444_formats */
   bool ycbcr2plane444Formats;

   /* VK_EXT_ycbcr_image_arrays */
   bool ycbcrImageArrays;

   /* VK_EXT_zero_initialize_device_memory */
   bool zeroInitializeDeviceMemory;

   /* VK_AMD_anti_lag */
   bool antiLag;

   /* VK_AMD_device_coherent_memory */
   bool deviceCoherentMemory;

   /* VK_AMD_gpa_interface */
   bool perfCounters;
   bool streamingPerfCounters;
   bool sqThreadTracing;
   bool clockModes;

   /* VK_AMD_shader_early_and_late_fragment_tests */
   bool shaderEarlyAndLateFragmentTestsAMD;

   /* VK_ANDROID_external_format_resolve */
   bool externalFormatResolve;

   /* VK_ARM_cooperative_matrix_layouts */
   bool cooperativeMatrixArmLayouts;

   /* VK_ARM_data_graph */
   bool dataGraph;
   bool dataGraphUpdateAfterBind;
   bool dataGraphSpecializationConstants;
   bool dataGraphDescriptorBuffer;
   bool dataGraphShaderModule;

   /* VK_ARM_data_graph_neural_accelerator_statistics */
   bool dataGraphNeuralAcceleratorStatistics;

   /* VK_ARM_data_graph_optical_flow */
   bool dataGraphOpticalFlow;

   /* VK_ARM_format_pack */
   bool formatPack;

   /* VK_ARM_performance_counters_by_region */
   bool performanceCountersByRegion;

   /* VK_ARM_pipeline_opacity_micromap */
   bool pipelineOpacityMicromap;

   /* VK_ARM_render_pass_striped */
   bool renderPassStriped;

   /* VK_ARM_scheduling_controls */
   bool schedulingControls;

   /* VK_ARM_shader_core_builtins */
   bool shaderCoreBuiltins;

   /* VK_ARM_shader_instrumentation */
   bool shaderInstrumentation;

   /* VK_ARM_tensors */
   bool tensorNonPacked;
   bool shaderTensorAccess;
   bool shaderStorageTensorArrayDynamicIndexing;
   bool shaderStorageTensorArrayNonUniformIndexing;
   bool descriptorBindingStorageTensorUpdateAfterBind;
   bool tensors;

   /* VK_ARM_tensors */
   bool descriptorBufferTensorDescriptors;

   /* VK_GOOGLE_hdr_smpte_st_209450_metadata */
   bool hdrSmpteSt209450;

   /* VK_HUAWEI_cluster_culling_shader */
   bool clustercullingShader;
   bool multiviewClusterCullingShader;

   /* VK_HUAWEI_hdr_vivid */
   bool hdrVivid;

   /* VK_HUAWEI_invocation_mask */
   bool invocationMask;

   /* VK_HUAWEI_subpass_shading */
   bool subpassShading;

   /* VK_IMG_relaxed_line_rasterization */
   bool relaxedLineRasterization;

   /* VK_INTEL_shader_integer_functions2 */
   bool shaderIntegerFunctions2;

   /* VK_MESA_image_alignment_control */
   bool imageAlignmentControl;

   /* VK_NV_cluster_acceleration_structure */
   bool clusterAccelerationStructure;

   /* VK_NV_command_buffer_inheritance */
   bool commandBufferInheritance;

   /* VK_NV_compute_occupancy_priority */
   bool computeOccupancyPriority;

   /* VK_NV_cooperative_matrix */
   bool cooperativeMatrixNV;
   bool cooperativeMatrixRobustBufferAccessNV;

   /* VK_NV_cooperative_matrix2 */
   bool cooperativeMatrixWorkgroupScope;
   bool cooperativeMatrixFlexibleDimensions;
   bool cooperativeMatrixReductionsNV;
   bool cooperativeMatrixConversionsNV;
   bool cooperativeMatrixPerElementOperationsNV;
   bool cooperativeMatrixTensorAddressing;
   bool cooperativeMatrixBlockLoads;

   /* VK_NV_cooperative_matrix_decode_vector */
   bool cooperativeMatrixDecodeVector;

   /* VK_NV_cooperative_vector */
   bool cooperativeVectorNV;
   bool cooperativeVectorTrainingNV;

   /* VK_NV_copy_memory_indirect */
   bool indirectCopy;

   /* VK_NV_corner_sampled_image */
   bool cornerSampledImage;

   /* VK_NV_coverage_reduction_mode */
   bool coverageReductionMode;

   /* VK_NV_dedicated_allocation_image_aliasing */
   bool dedicatedAllocationImageAliasing;

   /* VK_NV_descriptor_pool_overallocation */
   bool descriptorPoolOverallocation;

   /* VK_NV_device_diagnostics_config */
   bool diagnosticsConfig;

   /* VK_NV_device_generated_commands */
   bool deviceGeneratedCommandsNV;

   /* VK_NV_device_generated_commands_compute */
   bool deviceGeneratedCompute;
   bool deviceGeneratedComputePipelines;
   bool deviceGeneratedComputeCaptureReplay;

   /* VK_NV_extended_sparse_address_space */
   bool extendedSparseAddressSpace;

   /* VK_NV_external_memory_rdma */
   bool externalMemoryRDMA;

   /* VK_NV_fragment_shading_rate_enums */
   bool fragmentShadingRateEnums;
   bool supersampleFragmentShadingRates;
   bool noInvocationFragmentShadingRates;

   /* VK_NV_inherited_viewport_scissor */
   bool inheritedViewportScissor2D;

   /* VK_NV_linear_color_attachment */
   bool linearColorAttachment;

   /* VK_NV_mesh_shader */
   bool taskShaderNV;
   bool meshShaderNV;

   /* VK_NV_optical_flow */
   bool opticalFlow;

   /* VK_NV_partitioned_acceleration_structure */
   bool partitionedAccelerationStructure;

   /* VK_NV_per_stage_descriptor_set */
   bool perStageDescriptorSet;
   bool dynamicPipelineLayout;

   /* VK_NV_present_barrier */
   bool presentBarrier;

   /* VK_NV_present_metering */
   bool presentMetering;

   /* VK_NV_private_data_base_handle */
   bool privateDataBaseHandle;

   /* VK_NV_push_constant_bank */
   bool pushConstantBank;

   /* VK_NV_raw_access_chains */
   bool shaderRawAccessChains;

   /* VK_NV_ray_tracing_invocation_reorder */
   bool rayTracingInvocationReorderNV;

   /* VK_NV_ray_tracing_linear_swept_spheres */
   bool spheres;
   bool linearSweptSpheres;

   /* VK_NV_ray_tracing_motion_blur */
   bool rayTracingMotionBlur;
   bool rayTracingMotionBlurPipelineTraceRaysIndirect;

   /* VK_NV_ray_tracing_validation */
   bool rayTracingValidation;

   /* VK_NV_representative_fragment_test */
   bool representativeFragmentTest;

   /* VK_NV_scissor_exclusive */
   bool exclusiveScissor;

   /* VK_NV_shader_atomic_float16_vector */
   bool shaderFloat16VectorAtomics;

   /* VK_NV_shader_image_footprint */
   bool imageFootprint;

   /* VK_NV_shader_sm_builtins */
   bool shaderSMBuiltins;

   /* VK_NV_shading_rate_image */
   bool shadingRateImage;
   bool shadingRateCoarseSampleOrder;

   /* VK_NV_ycbcr_image_mipmaps */
   bool ycbcrImageMipmaps;

   /* VK_QCOM_cooperative_matrix_conversion */
   bool cooperativeMatrixConversion;

   /* VK_QCOM_data_graph_model */
   bool dataGraphModel;

   /* VK_QCOM_elapsed_timer_query */
   bool elapsedTimerQuery;

   /* VK_QCOM_filter_cubic_clamp */
   bool cubicRangeClamp;

   /* VK_QCOM_filter_cubic_weights */
   bool selectableCubicWeights;

   /* VK_QCOM_image_processing */
   bool textureSampleWeighted;
   bool textureBoxFilter;
   bool textureBlockMatch;

   /* VK_QCOM_image_processing2 */
   bool textureBlockMatch2;

   /* VK_QCOM_image_processing3 */
   bool imageGatherLinear;
   bool imageGatherExtendedModes;
   bool blockMatchExtendedClampToEdge;

   /* VK_QCOM_multiview_per_view_render_areas */
   bool multiviewPerViewRenderAreas;

   /* VK_QCOM_multiview_per_view_viewports */
   bool multiviewPerViewViewports;

   /* VK_QCOM_queue_perf_hint */
   bool queuePerfHint;

   /* VK_QCOM_shader_multiple_wait_queues */
   bool shaderMultipleWaitQueues;

   /* VK_QCOM_tile_memory_heap */
   bool tileMemoryHeap;

   /* VK_QCOM_tile_properties */
   bool tileProperties;

   /* VK_QCOM_tile_shading */
   bool tileShading;
   bool tileShadingFragmentStage;
   bool tileShadingColorAttachments;
   bool tileShadingDepthAttachments;
   bool tileShadingStencilAttachments;
   bool tileShadingInputAttachments;
   bool tileShadingSampledAttachments;
   bool tileShadingPerTileDraw;
   bool tileShadingPerTileDispatch;
   bool tileShadingDispatchTile;
   bool tileShadingApron;
   bool tileShadingAnisotropicApron;
   bool tileShadingAtomicOps;
   bool tileShadingImageProcessing;

   /* VK_QCOM_ycbcr_degamma */
   bool ycbcrDegamma;

   /* VK_QNX_external_memory_screen_buffer */
   bool screenBufferImport;

   /* VK_SEC_amigo_profiling */
   bool amigoProfiling;

   /* VK_SEC_pipeline_cache_incremental_mode */
   bool pipelineCacheIncrementalMode;

   /* VK_SEC_throttle_hint */
   bool throttleHint;

   /* VK_VALVE_buffer_device_address_allocation_alignment */
   bool bufferDeviceAddressAllocationAlignment;

   /* VK_VALVE_descriptor_set_host_mapping */
   bool descriptorSetHostMapping;

   /* VK_VALVE_fragment_density_map_layered */
   bool fragmentDensityMapLayered;

   /* VK_VALVE_shader_mixed_float_dot_product */
   bool shaderMixedFloatDotProductFloat16AccFloat32;
   bool shaderMixedFloatDotProductFloat16AccFloat16;
   bool shaderMixedFloatDotProductBFloat16Acc;
   bool shaderMixedFloatDotProductFloat8AccFloat32;

   /* VK_VALVE_video_encode_rgb_conversion */
   bool videoEncodeRgbConversion;

};

void
vk_set_physical_device_features(struct vk_features *all_features,
                                const VkPhysicalDeviceFeatures2 *pFeatures);

void
vk_set_physical_device_features_1_0(struct vk_features *all_features,
                                    const VkPhysicalDeviceFeatures *pFeatures);

#ifdef __cplusplus
}
#endif

#endif
