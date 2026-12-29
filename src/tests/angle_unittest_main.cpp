//
// Copyright 2013 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//

#include <string_view>

#include "GLSLANG/ShaderLang.h"
#include "common/span.h"
#include "common/unsafe_buffers.h"
#include "gtest/gtest.h"
#include "test_utils/runner/TestSuite.h"

class CompilerTestEnvironment : public testing::Environment
{
  public:
    void SetUp() override
    {
        if (!sh::Initialize())
        {
            FAIL() << "Failed to initialize the compiler.";
        }
    }

    void TearDown() override
    {
        if (!sh::Finalize())
        {
            FAIL() << "Failed to finalize the compiler.";
        }
    }
};

// This variable is also defined in test_utils_unittest_helper.
bool gVerbose = false;

int main(int argc, char **argv)
{
    // SAFETY: main() passes `argv` with `argc` pointers to NUL-terminated strings.
    const angle::Span<const char *const> args =
        ANGLE_UNSAFE_BUFFERS(angle::Span(argv, static_cast<size_t>(argc)));
    if (!args.empty())
    {
        for (const char *arg : args.subspan(1))
        {
            const std::string_view argView(arg);
            if (argView == "-v" || argView == "--verbose")
            {
                gVerbose = true;
            }
        }
    }

    angle::TestSuite testSuite(&argc, argv);
    testing::AddGlobalTestEnvironment(new CompilerTestEnvironment());
    return testSuite.run();
}
