//
// Copyright 2022 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//
// ProgramPipelineObjectPerfTest:
//   Performance tests switching program stages of a pipeline.
//

#include "ANGLEPerfTest.h"

#include <array>

#include "common/vector_utils.h"
#include "util/shader_utils.h"

using namespace angle;

namespace
{

constexpr unsigned int kIterationsPerStep = 1024;

struct ProgramPipelineObjectParams final : public RenderTestParams
{
    ProgramPipelineObjectParams()
    {
        iterationsPerStep = kIterationsPerStep;

        majorVersion = 3;
        minorVersion = 1;
        windowWidth  = 256;
        windowHeight = 256;
    }

    std::string story() const override
    {
        std::stringstream strstr;
        strstr << RenderTestParams::story();

        if (eglParameters.deviceType == EGL_PLATFORM_ANGLE_DEVICE_TYPE_NULL_ANGLE)
        {
            strstr << "_null";
        }

        if (warmUpPipelineCacheAtLink)
        {
            strstr << "_warm_up_at_link";
        }

        return strstr.str();
    }

    // Force pipeline cache warm up at link time, as program pipelines are relinked at every draw.
    bool warmUpPipelineCacheAtLink = false;
};

std::ostream &operator<<(std::ostream &os, const ProgramPipelineObjectParams &params)
{
    os << params.backendAndStory().substr(1);
    return os;
}

class ProgramPipelineObjectBenchmark
    : public ANGLERenderTest,
      public ::testing::WithParamInterface<ProgramPipelineObjectParams>
{
  public:
    ProgramPipelineObjectBenchmark();

    void initializeBenchmark() override;
    void destroyBenchmark() override;
    void drawBenchmark() override;

  protected:
    GLuint mVertProg1 = 0;
    GLuint mVertProg2 = 0;
    GLuint mFragProg1 = 0;
    GLuint mFragProg2 = 0;
    GLuint mPpo       = 0;
    GLuint mBuffer    = 0;

    GLint mRedLocation1   = -1;
    GLint mGreenLocation1 = -1;
    GLint mRedLocation2   = -1;
    GLint mGreenLocation2 = -1;
};

ProgramPipelineObjectBenchmark::ProgramPipelineObjectBenchmark()
    : ANGLERenderTest("ProgramPipelineObject", GetParam())
{}

void ProgramPipelineObjectBenchmark::initializeBenchmark()
{
    glGenProgramPipelines(1, &mPpo);
    glBindProgramPipeline(mPpo);

    // Create 2 separable vertex and fragment program objects from the same source.
    const GLchar *vertString = essl31_shaders::vs::Simple();
    const GLchar *fragString = R"(#version 310 es
precision highp float;
uniform float redColorIn;
uniform float greenColorIn;
out vec4 my_FragColor;
void main()
{
    my_FragColor = vec4(redColorIn, greenColorIn, 0.0, 1.0);
})";

    mVertProg1 = glCreateShaderProgramv(GL_VERTEX_SHADER, 1, &vertString);
    ASSERT_NE(mVertProg1, 0u);
    mVertProg2 = glCreateShaderProgramv(GL_VERTEX_SHADER, 1, &vertString);
    ASSERT_NE(mVertProg2, 0u);
    mFragProg1 = glCreateShaderProgramv(GL_FRAGMENT_SHADER, 1, &fragString);
    ASSERT_NE(mFragProg1, 0u);
    mFragProg2 = glCreateShaderProgramv(GL_FRAGMENT_SHADER, 1, &fragString);
    ASSERT_NE(mFragProg2, 0u);

    mRedLocation1   = glGetUniformLocation(mFragProg1, "redColorIn");
    mGreenLocation1 = glGetUniformLocation(mFragProg1, "greenColorIn");
    mRedLocation2   = glGetUniformLocation(mFragProg2, "redColorIn");
    mGreenLocation2 = glGetUniformLocation(mFragProg2, "greenColorIn");
    ASSERT_NE(mRedLocation1, -1);
    ASSERT_NE(mGreenLocation1, -1);
    ASSERT_NE(mRedLocation2, -1);
    ASSERT_NE(mGreenLocation2, -1);

    // Both vertex programs come from the same source, so they share the attribute location.
    const GLint positionLocation =
        glGetAttribLocation(mVertProg1, essl31_shaders::PositionAttrib());
    ASSERT_NE(positionLocation, -1);

    const std::array<Vector3, 6> kQuadVertices = {{
        Vector3(-1.0f, 1.0f, 0.5f),
        Vector3(-1.0f, -1.0f, 0.5f),
        Vector3(1.0f, -1.0f, 0.5f),
        Vector3(-1.0f, 1.0f, 0.5f),
        Vector3(1.0f, -1.0f, 0.5f),
        Vector3(1.0f, 1.0f, 0.5f),
    }};

    glGenBuffers(1, &mBuffer);
    glBindBuffer(GL_ARRAY_BUFFER, mBuffer);
    glBufferData(GL_ARRAY_BUFFER, sizeof(kQuadVertices), kQuadVertices.data(), GL_STATIC_DRAW);
    glVertexAttribPointer(positionLocation, 3, GL_FLOAT, GL_FALSE, 0, nullptr);
    glEnableVertexAttribArray(positionLocation);

    // Keep the GPU cost of each draw negligible, so the CPU cost of relinking the pipeline is what
    // gets measured.
    glViewport(0, 0, 1, 1);

    ASSERT_GL_NO_ERROR();
}

void ProgramPipelineObjectBenchmark::destroyBenchmark()
{
    glDeleteBuffers(1, &mBuffer);
    glDeleteProgramPipelines(1, &mPpo);
    glDeleteProgram(mVertProg1);
    glDeleteProgram(mVertProg2);
    glDeleteProgram(mFragProg1);
    glDeleteProgram(mFragProg2);
}

void ProgramPipelineObjectBenchmark::drawBenchmark()
{
    const ProgramPipelineObjectParams &params = GetParam();

    for (unsigned int iteration = 0; iteration < params.iterationsPerStep; ++iteration)
    {
        // Alternate between the two sets of programs, so the pipeline has to be relinked before
        // every draw.
        if (iteration % 2 == 0)
        {
            glUseProgramStages(mPpo, GL_VERTEX_SHADER_BIT, mVertProg1);
            glUseProgramStages(mPpo, GL_FRAGMENT_SHADER_BIT, mFragProg1);

            // Set the output color to red
            glProgramUniform1f(mFragProg1, mRedLocation1, 1.0);
            glProgramUniform1f(mFragProg1, mGreenLocation1, 0.0);
        }
        else
        {
            glUseProgramStages(mPpo, GL_VERTEX_SHADER_BIT, mVertProg2);
            glUseProgramStages(mPpo, GL_FRAGMENT_SHADER_BIT, mFragProg2);

            // Set the output color to green
            glProgramUniform1f(mFragProg2, mRedLocation2, 0.0);
            glProgramUniform1f(mFragProg2, mGreenLocation2, 1.0);
        }

        glDrawArrays(GL_TRIANGLES, 0, 6);
    }

    ASSERT_GL_NO_ERROR();
}

using namespace egl_platform;

ProgramPipelineObjectParams ProgramPipelineObjectVulkanParams()
{
    ProgramPipelineObjectParams params;
    params.eglParameters = VULKAN();
    return params;
}

ProgramPipelineObjectParams ProgramPipelineObjectVulkanNullParams()
{
    ProgramPipelineObjectParams params;
    params.eglParameters = VULKAN_NULL();
    return params;
}

ProgramPipelineObjectParams ProgramPipelineObjectVulkanWarmUpParams()
{
    ProgramPipelineObjectParams params;
    params.eglParameters = VULKAN();
    params.eglParameters.enable(Feature::WarmUpPipelineCacheAtLink);
    params.warmUpPipelineCacheAtLink = true;
    return params;
}

// Test performance of switching programs before a draw.
TEST_P(ProgramPipelineObjectBenchmark, Run)
{
    run();
}

ANGLE_INSTANTIATE_TEST(ProgramPipelineObjectBenchmark,
                       ProgramPipelineObjectVulkanParams(),
                       ProgramPipelineObjectVulkanNullParams(),
                       ProgramPipelineObjectVulkanWarmUpParams());

}  // anonymous namespace
