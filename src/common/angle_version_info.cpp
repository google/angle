//
// Copyright 2021 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//
// angle_version_info.cpp: ANGLE version queries.

#include "GLSLANG/ShaderLang.h"
#include "common/angle_version.h"

namespace angle
{
#if defined(__ANDROID__) && defined(ANGLE_UPSTREAM_COMMIT_DATE)
// Metadata for the latest upstream ANGLE commit in an Android roll, embedded by
// scripts/roll_aosp.sh via angle_commit.h (newline-terminated "key: value\n" entries,
// e.g. "commit-date: 2026-12-14T20:54:40Z\n" in UTC). Guarded on __ANDROID__ because
// ANGLE_PLATFORM_ANDROID is unset with ANGLE_ANDROID_DMA_BUF.
__attribute__((section(".angle_metadata"), used, retain, aligned(1))) const char kANGLEMetadata[] =
    "commit-date: " ANGLE_UPSTREAM_COMMIT_DATE "\n";
#endif  // defined(__ANDROID__) && defined(ANGLE_UPSTREAM_COMMIT_DATE)

int GetANGLERevision()
{
    return ANGLE_REVISION;
}

const char *GetANGLEVersionString()
{
    return ANGLE_VERSION_STRING;
}

// Create a static string out of ANGLE_VERSION_STRING for eglQueryString(EGL_VERSION) to return
// without having to construct one.
const char *GetANGLEEGLVersionString()
{
    return "1.5 (ANGLE " ANGLE_VERSION_STRING ")";
}

const char *GetANGLECommitHash()
{
    return ANGLE_COMMIT_HASH;
}

int GetANGLECommitHashSize()
{
    return ANGLE_COMMIT_HASH_SIZE;
}

const char *GetANGLEShaderProgramVersion()
{
    return ANGLE_PROGRAM_VERSION;
}

int GetANGLEShaderProgramVersionHashSize()
{
    return ANGLE_PROGRAM_VERSION_HASH_SIZE;
}

int GetANGLESHVersion()
{
    return ANGLE_SH_VERSION;
}
}  // namespace angle
