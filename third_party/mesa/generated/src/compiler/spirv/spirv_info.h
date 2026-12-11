/* DO NOT EDIT - This file is generated automatically by spirv_info_c.py script */

/*
 * Copyright (C) 2017 Intel Corporation
 * SPDX-License-Identifier: MIT
 */

#ifndef _SPIRV_INFO_H_
#define _SPIRV_INFO_H_

#include <stdbool.h>

#include "compiler/spirv/spirv.h"

struct spirv_capabilities {
   bool Matrix;
   bool Shader;
   bool Geometry;
   bool Tessellation;
   bool Addresses;
   bool Linkage;
   bool Kernel;
   bool Vector16;
   bool Float16Buffer;
   bool Float16;
   bool Float64;
   bool Int64;
   bool Int64Atomics;
   bool ImageBasic;
   bool ImageReadWrite;
   bool ImageMipmap;
   bool Pipes;
   bool Groups;
   bool DeviceEnqueue;
   bool LiteralSampler;
   bool AtomicStorage;
   bool Int16;
   bool TessellationPointSize;
   bool GeometryPointSize;
   bool ImageGatherExtended;
   bool StorageImageMultisample;
   bool UniformBufferArrayDynamicIndexing;
   bool SampledImageArrayDynamicIndexing;
   bool StorageBufferArrayDynamicIndexing;
   bool StorageImageArrayDynamicIndexing;
   bool ClipDistance;
   bool CullDistance;
   bool ImageCubeArray;
   bool SampleRateShading;
   bool ImageRect;
   bool SampledRect;
   bool GenericPointer;
   bool Int8;
   bool InputAttachment;
   bool SparseResidency;
   bool MinLod;
   bool Sampled1D;
   bool Image1D;
   bool SampledCubeArray;
   bool SampledBuffer;
   bool ImageBuffer;
   bool ImageMSArray;
   bool StorageImageExtendedFormats;
   bool ImageQuery;
   bool DerivativeControl;
   bool InterpolationFunction;
   bool TransformFeedback;
   bool GeometryStreams;
   bool StorageImageReadWithoutFormat;
   bool StorageImageWriteWithoutFormat;
   bool MultiViewport;
   bool SubgroupDispatch;
   bool NamedBarrier;
   bool PipeStorage;
   bool GroupNonUniform;
   bool GroupNonUniformVote;
   bool GroupNonUniformArithmetic;
   bool GroupNonUniformBallot;
   bool GroupNonUniformShuffle;
   bool GroupNonUniformShuffleRelative;
   bool GroupNonUniformClustered;
   bool GroupNonUniformQuad;
   bool ShaderLayer;
   bool ShaderViewportIndex;
   bool UniformDecoration;
   bool CoreBuiltinsARM;
   bool TileImageColorReadAccessEXT;
   bool TileImageDepthReadAccessEXT;
   bool TileImageStencilReadAccessEXT;
   bool TensorsARM;
   bool StorageTensorArrayDynamicIndexingARM;
   bool StorageTensorArrayNonUniformIndexingARM;
   bool GraphARM;
   bool CooperativeMatrixLayoutsARM;
   bool Float8EXT;
   bool Float8CooperativeMatrixEXT;
   bool Float6EXT;
   bool Float4EXT;
   bool Float8UnsignedE8M0EXT;
   bool MXInt8EXT;
   bool BitcastExtractEXT;
   bool FragmentShadingRateKHR;
   bool SubgroupBallotKHR;
   bool DrawParameters;
   bool WorkgroupMemoryExplicitLayoutKHR;
   bool WorkgroupMemoryExplicitLayout8BitAccessKHR;
   bool WorkgroupMemoryExplicitLayout16BitAccessKHR;
   bool SubgroupVoteKHR;
   union {
      bool StorageBuffer16BitAccess;
      bool StorageUniformBufferBlock16;
   };
   union {
      bool UniformAndStorageBuffer16BitAccess;
      bool StorageUniform16;
   };
   bool StoragePushConstant16;
   bool StorageInputOutput16;
   bool DeviceGroup;
   bool MultiView;
   bool VariablePointersStorageBuffer;
   bool VariablePointers;
   bool AtomicStorageOps;
   bool SampleMaskPostDepthCoverage;
   bool StorageBuffer8BitAccess;
   bool UniformAndStorageBuffer8BitAccess;
   bool StoragePushConstant8;
   bool DenormPreserve;
   bool DenormFlushToZero;
   bool SignedZeroInfNanPreserve;
   bool RoundingModeRTE;
   bool RoundingModeRTZ;
   bool RayQueryProvisionalKHR;
   bool RayQueryKHR;
   bool UntypedPointersKHR;
   bool RayTraversalPrimitiveCullingKHR;
   bool RayTracingKHR;
   bool TextureSampleWeightedQCOM;
   bool TextureBoxFilterQCOM;
   bool TextureBlockMatchQCOM;
   bool TileShadingQCOM;
   bool CooperativeMatrixConversionQCOM;
   bool TextureBlockMatch2QCOM;
   bool BFloat16MulAddQCOM;
   bool SubgroupSizeQCOM;
   bool VectorImageOperationsQCOM;
   bool MultipleWaitQueuesQCOM;
   bool ImageGatherLinearQCOM;
   bool ImageGatherExtendedModesQCOM;
   bool Float16ImageAMD;
   bool ImageGatherBiasLodAMD;
   bool FragmentMaskAMD;
   bool StencilExportEXT;
   bool ImageReadWriteLodAMD;
   bool Int64ImageEXT;
   bool ShaderClockKHR;
   bool ShaderEnqueueAMDX;
   bool QuadControlKHR;
   bool Int4TypeINTEL;
   bool Int4CooperativeMatrixINTEL;
   bool BFloat16TypeKHR;
   bool BFloat16DotProductKHR;
   bool BFloat16CooperativeMatrixKHR;
   bool AbortKHR;
   bool DescriptorHeapEXT;
   bool ConstantDataKHR;
   bool PoisonFreezeKHR;
   bool WeakLinkageAMD;
   bool RayTracingMultiLevelAccelerationStructureAMDX;
   bool RayQueryMultiLevelAccelerationStructureAMDX;
   bool SampleMaskOverrideCoverageNV;
   bool GeometryShaderPassthroughNV;
   union {
      bool ShaderViewportIndexLayerEXT;
      bool ShaderViewportIndexLayerNV;
   };
   bool ShaderViewportMaskNV;
   bool ShaderStereoViewNV;
   bool PerViewAttributesNV;
   bool FragmentFullyCoveredEXT;
   bool MeshShadingNV;
   bool ImageFootprintNV;
   bool MeshShadingEXT;
   union {
      bool FragmentBarycentricKHR;
      bool FragmentBarycentricNV;
   };
   union {
      bool ComputeDerivativeGroupQuadsKHR;
      bool ComputeDerivativeGroupQuadsNV;
   };
   union {
      bool FragmentDensityEXT;
      bool ShadingRateNV;
   };
   union {
      bool GroupNonUniformPartitionedEXT;
      bool GroupNonUniformPartitionedNV;
   };
   union {
      bool ShaderNonUniform;
      bool ShaderNonUniformEXT;
   };
   union {
      bool RuntimeDescriptorArray;
      bool RuntimeDescriptorArrayEXT;
   };
   union {
      bool InputAttachmentArrayDynamicIndexing;
      bool InputAttachmentArrayDynamicIndexingEXT;
   };
   union {
      bool UniformTexelBufferArrayDynamicIndexing;
      bool UniformTexelBufferArrayDynamicIndexingEXT;
   };
   union {
      bool StorageTexelBufferArrayDynamicIndexing;
      bool StorageTexelBufferArrayDynamicIndexingEXT;
   };
   union {
      bool UniformBufferArrayNonUniformIndexing;
      bool UniformBufferArrayNonUniformIndexingEXT;
   };
   union {
      bool SampledImageArrayNonUniformIndexing;
      bool SampledImageArrayNonUniformIndexingEXT;
   };
   union {
      bool StorageBufferArrayNonUniformIndexing;
      bool StorageBufferArrayNonUniformIndexingEXT;
   };
   union {
      bool StorageImageArrayNonUniformIndexing;
      bool StorageImageArrayNonUniformIndexingEXT;
   };
   union {
      bool InputAttachmentArrayNonUniformIndexing;
      bool InputAttachmentArrayNonUniformIndexingEXT;
   };
   union {
      bool UniformTexelBufferArrayNonUniformIndexing;
      bool UniformTexelBufferArrayNonUniformIndexingEXT;
   };
   union {
      bool StorageTexelBufferArrayNonUniformIndexing;
      bool StorageTexelBufferArrayNonUniformIndexingEXT;
   };
   bool RayTracingPositionFetchKHR;
   bool RayTracingNV;
   bool RayTracingMotionBlurNV;
   union {
      bool VulkanMemoryModel;
      bool VulkanMemoryModelKHR;
   };
   union {
      bool VulkanMemoryModelDeviceScope;
      bool VulkanMemoryModelDeviceScopeKHR;
   };
   union {
      bool PhysicalStorageBufferAddresses;
      bool PhysicalStorageBufferAddressesEXT;
   };
   union {
      bool ComputeDerivativeGroupLinearKHR;
      bool ComputeDerivativeGroupLinearNV;
   };
   bool RayTracingProvisionalKHR;
   bool CooperativeMatrixNV;
   bool FragmentShaderSampleInterlockEXT;
   bool FragmentShaderShadingRateInterlockEXT;
   bool ShaderSMBuiltinsNV;
   bool FragmentShaderPixelInterlockEXT;
   union {
      bool DemoteToHelperInvocation;
      bool DemoteToHelperInvocationEXT;
   };
   bool DisplacementMicromapNV;
   union {
      bool RayTracingOpacityMicromapKHR;
      bool RayTracingOpacityMicromapEXT;
   };
   bool ShaderInvocationReorderNV;
   bool ShaderInvocationReorderEXT;
   bool BindlessTextureNV;
   bool RayQueryPositionFetchKHR;
   bool CooperativeVectorNV;
   bool AtomicFloat16VectorNV;
   bool RayTracingDisplacementMicromapNV;
   bool RawAccessChainsNV;
   bool RayTracingSpheresGeometryNV;
   bool RayTracingLinearSweptSpheresGeometryNV;
   bool PushConstantBanksNV;
   bool LongVectorEXT;
   bool Shader64BitIndexingEXT;
   bool CooperativeMatrixConversionsEXT;
   union {
      bool CooperativeMatrixReductionsEXT;
      bool CooperativeMatrixReductionsNV;
   };
   bool CooperativeMatrixConversionsNV;
   union {
      bool CooperativeMatrixPerElementOperationsEXT;
      bool CooperativeMatrixPerElementOperationsNV;
   };
   bool CooperativeMatrixTensorAddressingNV;
   bool CooperativeMatrixBlockLoadsNV;
   bool CooperativeVectorTrainingNV;
   bool RayTracingClusterAccelerationStructureNV;
   bool CooperativeMatrixGetCoordinateEXT;
   bool TensorAddressingNV;
   bool CooperativeMatrixDecodeVectorNV;
   bool ShaderEarlyAndLateFragmentTestsEXT;
   bool CooperativeVectorEXT;
   bool CooperativeVectorTrainingEXT;
   bool SubgroupShuffleINTEL;
   bool SubgroupBufferBlockIOINTEL;
   bool SubgroupImageBlockIOINTEL;
   bool SubgroupImageMediaBlockIOINTEL;
   bool RoundToInfinityINTEL;
   bool FloatingPointModeINTEL;
   bool IntegerFunctions2INTEL;
   bool FunctionPointersINTEL;
   bool IndirectReferencesINTEL;
   bool AsmINTEL;
   bool AtomicFloat32MinMaxEXT;
   bool AtomicFloat64MinMaxEXT;
   bool AtomicFloat16MinMaxEXT;
   bool VectorComputeINTEL;
   bool VectorAnyINTEL;
   bool ExpectAssumeKHR;
   bool SubgroupAvcMotionEstimationINTEL;
   bool SubgroupAvcMotionEstimationIntraINTEL;
   bool SubgroupAvcMotionEstimationChromaINTEL;
   bool VariableLengthArrayINTEL;
   bool FunctionFloatControlINTEL;
   union {
      bool FPGAMemoryAttributesALTERA;
      bool FPGAMemoryAttributesINTEL;
   };
   bool FPFastMathModeINTEL;
   union {
      bool ArbitraryPrecisionIntegersALTERA;
      bool ArbitraryPrecisionIntegersINTEL;
   };
   union {
      bool ArbitraryPrecisionFloatingPointALTERA;
      bool ArbitraryPrecisionFloatingPointINTEL;
   };
   bool UnstructuredLoopControlsINTEL;
   union {
      bool FPGALoopControlsALTERA;
      bool FPGALoopControlsINTEL;
   };
   bool KernelAttributesINTEL;
   bool FPGAKernelAttributesINTEL;
   union {
      bool FPGAMemoryAccessesALTERA;
      bool FPGAMemoryAccessesINTEL;
   };
   union {
      bool FPGAClusterAttributesALTERA;
      bool FPGAClusterAttributesINTEL;
   };
   union {
      bool LoopFuseALTERA;
      bool LoopFuseINTEL;
   };
   union {
      bool FPGADSPControlALTERA;
      bool FPGADSPControlINTEL;
   };
   bool MemoryAccessAliasingINTEL;
   union {
      bool FPGAInvocationPipeliningAttributesALTERA;
      bool FPGAInvocationPipeliningAttributesINTEL;
   };
   union {
      bool FPGABufferLocationALTERA;
      bool FPGABufferLocationINTEL;
   };
   union {
      bool ArbitraryPrecisionFixedPointALTERA;
      bool ArbitraryPrecisionFixedPointINTEL;
   };
   union {
      bool USMStorageClassesALTERA;
      bool USMStorageClassesINTEL;
   };
   union {
      bool RuntimeAlignedAttributeALTERA;
      bool RuntimeAlignedAttributeINTEL;
   };
   union {
      bool IOPipesALTERA;
      bool IOPipesINTEL;
   };
   union {
      bool BlockingPipesALTERA;
      bool BlockingPipesINTEL;
   };
   union {
      bool FPGARegALTERA;
      bool FPGARegINTEL;
   };
   union {
      bool DotProductInputAll;
      bool DotProductInputAllKHR;
   };
   union {
      bool DotProductInput4x8Bit;
      bool DotProductInput4x8BitKHR;
   };
   union {
      bool DotProductInput4x8BitPacked;
      bool DotProductInput4x8BitPackedKHR;
   };
   union {
      bool DotProduct;
      bool DotProductKHR;
   };
   bool RayCullMaskKHR;
   bool CooperativeMatrixKHR;
   bool ReplicatedCompositesEXT;
   bool BitInstructions;
   bool GroupNonUniformRotateKHR;
   bool FloatControls2;
   bool FMAKHR;
   bool RayTracingOpacityMicromapExecutionModeKHR;
   bool AtomicFloat32AddEXT;
   bool AtomicFloat64AddEXT;
   bool LongCompositesINTEL;
   union {
      bool OptNoneEXT;
      bool OptNoneINTEL;
   };
   bool AtomicFloat16AddEXT;
   bool DebugInfoModuleINTEL;
   bool BFloat16ConversionINTEL;
   union {
      bool SplitBarrierEXT;
      bool SplitBarrierINTEL;
   };
   bool ArithmeticFenceEXT;
   union {
      bool FPGAClusterAttributesV2ALTERA;
      bool FPGAClusterAttributesV2INTEL;
   };
   bool FPGAKernelAttributesv2INTEL;
   union {
      bool TaskSequenceALTERA;
      bool TaskSequenceINTEL;
   };
   bool FPMaxErrorINTEL;
   union {
      bool FPGALatencyControlALTERA;
      bool FPGALatencyControlINTEL;
   };
   union {
      bool FPGAArgumentInterfacesALTERA;
      bool FPGAArgumentInterfacesINTEL;
   };
   bool DeviceBarrierINTEL;
   bool GlobalVariableHostAccessINTEL;
   union {
      bool GlobalVariableFPGADecorationsALTERA;
      bool GlobalVariableFPGADecorationsINTEL;
   };
   bool SubgroupBitcastShuffleINTEL;
   bool Float8MatrixMultiplyAccumulateINTEL;
   bool Float4MatrixMultiplyAccumulateINTEL;
   bool FloatConversionsFToFINTEL;
   bool FloatConversionsFToSINTEL;
   bool SubgroupBufferPrefetchINTEL;
   bool BFloat16ArithmeticEXT;
   bool Subgroup2DBlockIOINTEL;
   bool Subgroup2DBlockTransformINTEL;
   bool Subgroup2DBlockTransposeINTEL;
   bool SubgroupMatrixMultiplyAccumulateINTEL;
   bool TernaryBitwiseFunctionINTEL;
   bool UntypedVariableLengthArrayINTEL;
   bool SpecConditionalINTEL;
   bool FunctionVariantsINTEL;
   bool AtomicBFloat16AddINTEL;
   bool AtomicBFloat16MinMaxINTEL;
   bool PredicatedIOINTEL;
   bool AtomicInt16CompareExchangeINTEL;
   bool Int16AtomicsINTEL;
   bool AtomicBFloat16LoadStoreINTEL;
   bool RoundedDivideSqrtINTEL;
   bool PauseINTEL;
   bool GroupUniformArithmeticKHR;
   bool TensorFloat32RoundingINTEL;
   bool MaskedGatherScatterINTEL;
   bool CacheControlsINTEL;
   bool RegisterLimitsINTEL;
   bool BindlessImagesINTEL;
   bool DotProductFloat16AccFloat32VALVE;
   bool DotProductFloat16AccFloat16VALVE;
   bool DotProductBFloat16AccVALVE;
   bool DotProductFloat8AccFloat32VALVE;
   bool IntrinsicSAMSUNG;
};

bool spirv_capabilities_get(const struct spirv_capabilities *caps,
                            SpvCapability cap);
void spirv_capabilities_set(struct spirv_capabilities *caps,
                            SpvCapability cap, bool enabled);

const char *spirv_addressingmodel_to_string(SpvAddressingModel v);
const char *spirv_builtin_to_string(SpvBuiltIn v);
const char *spirv_capability_to_string(SpvCapability v);
const char *spirv_decoration_to_string(SpvDecoration v);
const char *spirv_dim_to_string(SpvDim v);
const char *spirv_executionmode_to_string(SpvExecutionMode v);
const char *spirv_executionmodel_to_string(SpvExecutionModel v);
const char *spirv_fproundingmode_to_string(SpvFPRoundingMode v);
const char *spirv_functionparameterattribute_to_string(SpvFunctionParameterAttribute v);
const char *spirv_imageformat_to_string(SpvImageFormat v);
const char *spirv_imageoperands_to_string(SpvImageOperandsMask v);
const char *spirv_memorymodel_to_string(SpvMemoryModel v);
const char *spirv_storageclass_to_string(SpvStorageClass v);
const char *spirv_op_to_string(SpvOp v);

#endif /* SPIRV_INFO_H */
