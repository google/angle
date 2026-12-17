//
// Copyright 2026 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//

#include <variant>

#include "test_utils/ANGLETest.h"

#include "common/gl_enum_utils.h"
#include "test_utils/angle_test_configs.h"
#include "test_utils/gl_raii.h"
#include "util/random_utils.h"
#include "util/shader_utils.h"
#include "util/test_utils.h"

using namespace angle;

namespace
{

class initializeColorAttachmentWithWhiteTest : public ANGLETest<>
{
  protected:
    initializeColorAttachmentWithWhiteTest()
    {
        setConfigRedBits(8);
        setConfigGreenBits(8);
        setConfigBlueBits(8);
        setConfigAlphaBits(8);
    }
};

// Test app bug workaround feature flag. InitializeColorAttachmentWithWhite should always clear the
// fbo color attachment to white even if not covered by quad.
TEST_P(initializeColorAttachmentWithWhiteTest, Run)
{
    constexpr uint32_t kWidth  = 128;
    constexpr uint32_t kHeight = 128;

    GLTexture texture;
    glBindTexture(GL_TEXTURE_2D, texture);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, kWidth, kHeight, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);

    GLFramebuffer fbo;
    glBindFramebuffer(GL_FRAMEBUFFER, fbo);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, texture, 0);
    glViewport(0, 0, kWidth, kHeight);

    // Draw top half with red
    ANGLE_GL_PROGRAM(redProgram, essl1_shaders::vs::Simple(), essl1_shaders::fs::Red());
    glScissor(0, 0, kWidth, kHeight / 2);
    glEnable(GL_SCISSOR_TEST);
    drawQuad(redProgram, essl1_shaders::PositionAttrib(), 0.5f);

    // The top half should be red
    EXPECT_PIXEL_RECT_EQ(0, 0, kWidth, kHeight / 2, GLColor::red);
    // The bottom half is un-rendered, should be white
    EXPECT_PIXEL_RECT_EQ(0, kHeight / 2, kWidth, kHeight / 2, GLColor::white);
}

GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(initializeColorAttachmentWithWhiteTest);
ANGLE_INSTANTIATE_TEST(initializeColorAttachmentWithWhiteTest,
                       ES3_VULKAN().enable(Feature::InitializeColorAttachmentWithWhite));

class InitializeAcquiredSwapchainImagesWithBlackTest : public ANGLETest<>
{
  protected:
    InitializeAcquiredSwapchainImagesWithBlackTest()
    {
        setConfigRedBits(8);
        setConfigGreenBits(8);
        setConfigBlueBits(8);
        setConfigAlphaBits(8);
    }

    // Mimic an app that issues glClear(0) and only renders part of the window.  The part it does
    // not render to should be opaque black instead of undefined.
    void testUnrenderedRegionIsBlack()
    {
        const int w = getWindowWidth();
        const int h = getWindowHeight();

        ANGLE_GL_PROGRAM(greenProgram, essl1_shaders::vs::Simple(), essl1_shaders::fs::Green());

        for (int frame = 0; frame < 4; ++frame)
        {
            glDisable(GL_SCISSOR_TEST);
            glClear(0);

            glScissor(0, 0, w, h / 2);
            glEnable(GL_SCISSOR_TEST);
            drawQuad(greenProgram, essl1_shaders::PositionAttrib(), 0.5f);

            EXPECT_PIXEL_RECT_EQ(0, 0, w, h / 2, GLColor::green);
            EXPECT_PIXEL_RECT_EQ(0, h / 2, w, h - h / 2, GLColor::black);

            // Fill the whole window with a different color before swapping, so that if the
            // contents were retained, the next frame would observe red instead of black.
            glDisable(GL_SCISSOR_TEST);
            glClearColor(1, 0, 0, 1);
            glClear(GL_COLOR_BUFFER_BIT);
            swapBuffers();
        }
        ASSERT_GL_NO_ERROR();
    }

    // The app's own clears, including a partial (scissored) clear, should still take effect over
    // the workaround's clear.
    void testAppClearOverridesWorkaround()
    {
        const int w = getWindowWidth();
        const int h = getWindowHeight();

        for (int frame = 0; frame < 3; ++frame)
        {
            // Full clear by the app.
            glDisable(GL_SCISSOR_TEST);
            glClearColor(0, 0, 1, 1);
            glClear(GL_COLOR_BUFFER_BIT);
            EXPECT_PIXEL_RECT_EQ(0, 0, w, h, GLColor::blue);
            swapBuffers();

            // Partial clear by the app; the rest is black.
            glScissor(0, 0, w, h / 2);
            glEnable(GL_SCISSOR_TEST);
            glClearColor(1, 1, 0, 1);
            glClear(GL_COLOR_BUFFER_BIT);
            EXPECT_PIXEL_RECT_EQ(0, 0, w, h / 2, GLColor::yellow);
            EXPECT_PIXEL_RECT_EQ(0, h / 2, w, h - h / 2, GLColor::black);
            swapBuffers();
        }
        ASSERT_GL_NO_ERROR();
    }
};

// Same as above, with a multisampled default framebuffer.
class InitializeAcquiredSwapchainImagesWithBlackTestMultisample
    : public InitializeAcquiredSwapchainImagesWithBlackTest
{
  protected:
    InitializeAcquiredSwapchainImagesWithBlackTestMultisample()
    {
        setSamples(4);
        setMultisampleEnabled(true);
    }
};

// Test app bug workaround feature flag.  With InitializeAcquiredSwapchainImagesWithBlack, the part
// of the default framebuffer that the app does not render to after a swap should be opaque black
// instead of undefined.
TEST_P(InitializeAcquiredSwapchainImagesWithBlackTest, UnrenderedRegionIsBlack)
{
    testUnrenderedRegionIsBlack();
}

// Test that the app's own clears still take effect over the workaround's clear, including a
// partial (scissored) clear.
TEST_P(InitializeAcquiredSwapchainImagesWithBlackTest, AppClearOverridesWorkaround)
{
    testAppClearOverridesWorkaround();
}

// Same as UnrenderedRegionIsBlack, with a multisampled default framebuffer.
TEST_P(InitializeAcquiredSwapchainImagesWithBlackTestMultisample, UnrenderedRegionIsBlack)
{
    testUnrenderedRegionIsBlack();
}

// Same as AppClearOverridesWorkaround, with a multisampled default framebuffer.
TEST_P(InitializeAcquiredSwapchainImagesWithBlackTestMultisample, AppClearOverridesWorkaround)
{
    testAppClearOverridesWorkaround();
}

GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(InitializeAcquiredSwapchainImagesWithBlackTest);
ANGLE_INSTANTIATE_TEST(InitializeAcquiredSwapchainImagesWithBlackTest,
                       ES3_VULKAN().enable(Feature::InitializeAcquiredSwapchainImagesWithBlack));

GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(
    InitializeAcquiredSwapchainImagesWithBlackTestMultisample);
ANGLE_INSTANTIATE_TEST(InitializeAcquiredSwapchainImagesWithBlackTestMultisample,
                       ES3_VULKAN().enable(Feature::InitializeAcquiredSwapchainImagesWithBlack));

}  // anonymous namespace
