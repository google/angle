//
// Copyright 2015 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//

// BindGeneratesResourceTest.cpp : Tests of the GL_CHROMIUM_bind_generates_resource extension.

#include "test_utils/ANGLETest.h"
#include "test_utils/gl_raii.h"

#include <memory>
#include <vector>

namespace angle
{
class ContextLostTest : public ANGLETest<>
{
  protected:
    ContextLostTest() {}

    void testSetUp() override
    {
        if (IsEGLClientExtensionEnabled("EGL_EXT_create_context_robustness"))
        {
            setContextResetStrategy(EGL_LOSE_CONTEXT_ON_RESET_EXT);
        }
        else
        {
            setContextResetStrategy(EGL_NO_RESET_NOTIFICATION_EXT);
        }
    }
};

// GL_CHROMIUM_lose_context is implemented in the frontend
TEST_P(ContextLostTest, ExtensionStringExposed)
{
    EXPECT_TRUE(EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));
}

// Use GL_CHROMIUM_lose_context to lose a context and verify using GL_EXT_robustness
TEST_P(ContextLostTest, BasicUsageEXT)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_EXT_robustness") ||
                       !IsEGLClientExtensionEnabled("EGL_EXT_create_context_robustness"));

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);
    EXPECT_GL_NO_ERROR();
    EXPECT_GLENUM_EQ(glGetGraphicsResetStatusEXT(), GL_GUILTY_CONTEXT_RESET);

    // Errors should be continually generated
    for (size_t i = 0; i < 10; i++)
    {
        glBindTexture(GL_TEXTURE_2D, 0);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    }
}

// Regression test for b/586646611: verify that a lost context is not re-armed in the valid-context
// TLS slot by eglMakeCurrent or eglDestroyContext.
TEST_P(ContextLostTest, RemainsLostAfterMakeCurrent)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));

    EGLWindow *window      = getEGLWindow();
    EGLDisplay display     = window->getDisplay();
    EGLSurface drawSurface = eglGetCurrentSurface(EGL_DRAW);
    EGLSurface readSurface = eglGetCurrentSurface(EGL_READ);
    EGLContext lostContext = window->getContext();

    EGLContext otherContext = window->createContext(EGL_NO_CONTEXT, nullptr);
    ASSERT_NE(EGL_NO_CONTEXT, otherContext);

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);
    EXPECT_GL_NO_ERROR();

    auto expectContextStillLost = [lostContext]() {
        EXPECT_EQ(lostContext, eglGetCurrentContext());
        GLuint buffer = 0;
        glGenBuffers(1, &buffer);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
        EXPECT_EQ(0u, buffer);

        glBindTexture(GL_TEXTURE_2D, 0);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    };

    expectContextStillLost();

    // No-op eglMakeCurrent on the already-current lost context.
    ASSERT_EGL_TRUE(eglMakeCurrent(display, drawSurface, readSurface, lostContext));
    expectContextStillLost();

    // Round-trip through another valid context and back to the lost context.
    ASSERT_EGL_TRUE(eglMakeCurrent(display, drawSurface, readSurface, otherContext));
    glBindTexture(GL_TEXTURE_2D, 0);
    EXPECT_GL_NO_ERROR();

    ASSERT_EGL_TRUE(eglMakeCurrent(display, drawSurface, readSurface, lostContext));
    expectContextStillLost();

    // Destroying another context while the lost context is current also syncs TLS.
    ASSERT_EGL_TRUE(eglDestroyContext(display, otherContext));
    expectContextStillLost();

    // Unbind and re-bind the lost context.
    ASSERT_EGL_TRUE(eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT));
    ASSERT_EGL_TRUE(eglMakeCurrent(display, drawSurface, readSurface, lostContext));
    expectContextStillLost();
}

// Use GL_CHROMIUM_lose_context to lose a context and verify using GL_KHR_robustness
TEST_P(ContextLostTest, BasicUsageKHR)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_KHR_robustness") ||
                       !IsEGLClientExtensionEnabled("EGL_EXT_create_context_robustness"));

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);
    EXPECT_GL_NO_ERROR();
    EXPECT_GLENUM_EQ(glGetGraphicsResetStatusKHR(), GL_GUILTY_CONTEXT_RESET);

    // Errors should be continually generated
    for (size_t i = 0; i < 10; i++)
    {
        glBindTexture(GL_TEXTURE_2D, 0);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    }
}

// When context is lost, polling queries such as glGetSynciv with GL_SYNC_STATUS should always
// return GL_SIGNALED
TEST_P(ContextLostTest, PollingQuery)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));
    ANGLE_SKIP_TEST_IF(getClientMajorVersion() < 3);

    GLsync sync = glFenceSync(GL_SYNC_GPU_COMMANDS_COMPLETE, 0);
    EXPECT_GL_NO_ERROR();

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);
    EXPECT_GL_NO_ERROR();

    GLint syncStatus = 0;
    glGetSynciv(sync, GL_SYNC_STATUS, 1, nullptr, &syncStatus);
    EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    EXPECT_GLENUM_EQ(syncStatus, GL_SIGNALED);

    // Check that the query fails and the result is unmodified for other queries
    GLint syncCondition = 0xBADF00D;
    glGetSynciv(sync, GL_SYNC_CONDITION, 1, nullptr, &syncCondition);
    EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    EXPECT_GLENUM_EQ(syncCondition, 0xBADF00D);
}

// When context is lost, polling queries such as glGetSynciv with GL_SYNC_STATUS should always
// return GL_SIGNALED
TEST_P(ContextLostTest, ParallelCompileReadyQuery)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_KHR_parallel_shader_compile"));

    GLuint vs = CompileShader(GL_VERTEX_SHADER, essl1_shaders::vs::Simple());
    GLuint fs = CompileShader(GL_FRAGMENT_SHADER, essl1_shaders::fs::UniformColor());

    GLuint program = glCreateProgram();
    glAttachShader(program, vs);
    glAttachShader(program, fs);
    glLinkProgram(program);

    EXPECT_GL_NO_ERROR();

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);
    EXPECT_GL_NO_ERROR();

    GLint shaderCompletionStatus = 0;
    glGetShaderiv(vs, GL_COMPLETION_STATUS_KHR, &shaderCompletionStatus);
    EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    EXPECT_GLENUM_EQ(shaderCompletionStatus, GL_TRUE);

    GLint programCompletionStatus = 0;
    glGetProgramiv(program, GL_COMPLETION_STATUS_KHR, &programCompletionStatus);
    EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    EXPECT_GLENUM_EQ(programCompletionStatus, GL_TRUE);

    // Check that the query fails and the result is unmodified for other queries
    GLint shaderType = 0xBADF00D;
    glGetShaderiv(vs, GL_SHADER_TYPE, &shaderType);
    EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    EXPECT_GLENUM_EQ(shaderType, 0xBADF00D);

    GLint linkStatus = 0xBADF00D;
    glGetProgramiv(program, GL_LINK_STATUS, &linkStatus);
    EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    EXPECT_GLENUM_EQ(linkStatus, 0xBADF00D);
}

// Use GL_CHROMIUM_lose_context to lose a context and verify using glGetQueryObject* functions
TEST_P(ContextLostTest, QueryObject)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));
    bool disjointTimerQueryEnabled = IsGLExtensionEnabled("GL_EXT_disjoint_timer_query");

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);
    EXPECT_GL_NO_ERROR();

    if (getClientMajorVersion() >= 3)
    {
        GLuint uint_res;
        glGetQueryObjectuiv(0, GL_QUERY_RESULT_AVAILABLE, &uint_res);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
        EXPECT_GLENUM_EQ(uint_res, GL_TRUE);
    }

    if (disjointTimerQueryEnabled)
    {
        GLint int_res;
        glGetQueryObjectivEXT(0, GL_QUERY_RESULT_AVAILABLE, &int_res);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
        EXPECT_GLENUM_EQ(int_res, GL_TRUE);
    }
}

class ContextLostTestES32 : public ContextLostTest
{};

// Use GL_CHROMIUM_lose_context to lose a context and verify using GLES 3.2 function
TEST_P(ContextLostTestES32, BasicUsage)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));
    ANGLE_SKIP_TEST_IF(!IsEGLClientExtensionEnabled("EGL_EXT_create_context_robustness"));

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);
    EXPECT_GL_NO_ERROR();
    EXPECT_GLENUM_EQ(glGetGraphicsResetStatus(), GL_GUILTY_CONTEXT_RESET);

    // Errors should be continually generated
    for (size_t i = 0; i < 10; i++)
    {
        glBindTexture(GL_TEXTURE_2D, 0);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    }
}

class ContextLostSkipValidationTest : public ANGLETest<>
{
  protected:
    ContextLostSkipValidationTest() {}

    void testSetUp() override
    {
        if (IsEGLClientExtensionEnabled("EGL_EXT_create_context_robustness"))
        {
            setContextResetStrategy(EGL_LOSE_CONTEXT_ON_RESET_EXT);
            setNoErrorEnabled(true);
        }
        else
        {
            setContextResetStrategy(EGL_NO_RESET_NOTIFICATION_EXT);
        }
    }
};

// Use GL_CHROMIUM_lose_context to lose a context and verify
TEST_P(ContextLostSkipValidationTest, LostNoErrorGetProgram)
{
    ANGLE_SKIP_TEST_IF(!EnsureGLExtensionEnabled("GL_CHROMIUM_lose_context"));

    GLuint program = glCreateProgram();

    glLoseContextCHROMIUM(GL_GUILTY_CONTEXT_RESET, GL_INNOCENT_CONTEXT_RESET);

    GLint val = 0;
    glGetProgramiv(program, GL_INFO_LOG_LENGTH, &val);  // Should not crash.
}

// Test fixture for tests that induce GPU timeout / hardware resets and expect context loss.
// When context loss occurs, the underlying native driver marks its context destroyed.
// Subsequent cleanup calls (such as deleting framebuffers and textures or EGL teardown)
// can trigger driver debug error callbacks. Holding ScopedIgnorePlatformMessages as a member
// unconditionally suppresses these spurious platform errors across the test body and teardown,
// while forcing a clean display recreation for subsequent tests.
class ExpectContextLossTest : public ANGLETest<>
{
  protected:
    ExpectContextLossTest()
    {
        setWindowWidth(64);
        setWindowHeight(64);
        setWebGLCompatibilityEnabled(true);
        setContextResetStrategy(EGL_LOSE_CONTEXT_ON_RESET_EXT);
    }

    void testSetUp() override
    {
        // Created in testSetUp() so it runs after ANGLETestSetUp() resets ignoreMessages to false.
        mIgnorePlatformMessages = std::make_unique<ScopedIgnorePlatformMessages>();
    }

    void testTearDown() override
    {
        // Destroy the GL window before ANGLETestTearDown() calls swapBuffers(), which would
        // otherwise fail with EGL_CONTEXT_LOST when a test triggers notifyDeviceLost().
        getGLWindow()->destroyGL();
        forceNewDisplay();
    }

    void runReadPixelsNoMemoryLeakOnContextLossTest()
    {
        constexpr GLsizei kWidth      = 64;
        constexpr GLsizei kHeight     = 64;
        constexpr size_t kTextureSize = kWidth * kHeight * sizeof(GLColor);
        constexpr uint8_t kSentinel   = 0xEE;

        // Set up an RGBA8 texture-backed FBO with non-zero contents.
        const std::vector<GLColor> srcData(kWidth * kHeight, GLColor(0x11, 0x22, 0x33, 0xFF));

        GLTexture srcTex;
        glBindTexture(GL_TEXTURE_2D, srcTex);
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, kWidth, kHeight, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                     srcData.data());
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);

        GLFramebuffer srcFbo;
        glBindFramebuffer(GL_FRAMEBUFFER, srcFbo);
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, srcTex, 0);
        EXPECT_GL_FRAMEBUFFER_COMPLETE(GL_FRAMEBUFFER);
        ASSERT_GL_NO_ERROR();

        // Initialize the readback buffer with garbage to verify the backend explicitly writes
        // zeros.
        std::vector<uint8_t> readback(kTextureSize, kSentinel);
        glReadPixels(0, 0, kWidth, kHeight, GL_RGBA, GL_UNSIGNED_BYTE, readback.data());
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);

        for (size_t i = 0; i < kTextureSize; ++i)
        {
            ASSERT_EQ(0u, readback[i]) << "Non-zero byte at index " << i;
        }

        // Subsequent GL calls must also fail with GL_CONTEXT_LOST, including on non-hardened
        // contexts.
        glBindTexture(GL_TEXTURE_2D, 0);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);
    }

    void runReadPixelsPBOMarksDeviceLostTest()
    {
        constexpr GLsizei kWidth      = 64;
        constexpr GLsizei kHeight     = 64;
        constexpr size_t kTextureSize = kWidth * kHeight * sizeof(GLColor);

        EGLWindow *const window       = getEGLWindow();
        const EGLDisplay display      = window->getDisplay();
        const EGLSurface drawSurface  = eglGetCurrentSurface(EGL_DRAW);
        const EGLSurface readSurface  = eglGetCurrentSurface(EGL_READ);
        const EGLContext mainContext  = window->getContext();
        const EGLContext shareContext = window->createContext(mainContext, nullptr);
        ASSERT_NE(EGL_NO_CONTEXT, shareContext);

        const std::vector<GLColor> srcData(kWidth * kHeight, GLColor(0x11, 0x22, 0x33, 0xFF));

        GLTexture srcTex;
        glBindTexture(GL_TEXTURE_2D, srcTex);
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, kWidth, kHeight, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                     srcData.data());

        GLFramebuffer srcFbo;
        glBindFramebuffer(GL_FRAMEBUFFER, srcFbo);
        glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, srcTex, 0);
        EXPECT_GL_FRAMEBUFFER_COMPLETE(GL_FRAMEBUFFER);

        GLBuffer pbo;
        glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo);
        glBufferData(GL_PIXEL_PACK_BUFFER, kTextureSize, nullptr, GL_STREAM_READ);
        ASSERT_GL_NO_ERROR();

        glReadPixels(0, 0, kWidth, kHeight, GL_RGBA, GL_UNSIGNED_BYTE, nullptr);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);

        void *const mapped =
            glMapBufferRange(GL_PIXEL_PACK_BUFFER, 0, kTextureSize, GL_MAP_READ_BIT);
        EXPECT_EQ(nullptr, mapped);
        EXPECT_GL_ERROR(GL_CONTEXT_LOST);

        // Since the device is lost, making the shared context current must also fail with
        // EGL_CONTEXT_LOST so it cannot map or read the tainted PBO.
        EXPECT_EGL_FALSE(eglMakeCurrent(display, drawSurface, readSurface, shareContext));
        EXPECT_EGL_ERROR(EGL_CONTEXT_LOST);

        // Destroying the shared context also fails with EGL_CONTEXT_LOST while the device is lost;
        // testTearDown() terminates the display cleanly via destroyGL().
        EXPECT_EGL_FALSE(eglDestroyContext(display, shareContext));
        EXPECT_EGL_ERROR(EGL_CONTEXT_LOST);
    }

  private:
    std::unique_ptr<ScopedIgnorePlatformMessages> mIgnorePlatformMessages;
};

// Disables WebGL compatibility and context hardening so ErrorSet::handleError() does not
// automatically mark the context lost on backend errors, ensuring tests verify that the backend
// explicitly marks the device lost.
class ExpectContextLossNonHardenedTest : public ExpectContextLossTest
{
  protected:
    ExpectContextLossNonHardenedTest()
    {
        setWebGLCompatibilityEnabled(false);
        setHardenedContextEnabled(false);
    }
};

// Tests that readPixels zeroes the readback buffer and reports GL_CONTEXT_LOST when a device
// reset occurs during readback.
TEST_P(ExpectContextLossTest, ReadPixelsNoMemoryLeakOnContextLoss)
{
    runReadPixelsNoMemoryLeakOnContextLossTest();
}

// Tests that readPixels into a pixel pack buffer marks the device lost when a reset occurs during
// readback so subsequent buffer maps fail across contexts.
TEST_P(ExpectContextLossTest, ReadPixelsPBOMarksDeviceLost)
{
    runReadPixelsPBOMarksDeviceLostTest();
}

// Verifies that readPixels zeroes the readback buffer and explicitly marks the device lost on a
// reset on non-hardened, non-WebGL contexts.
TEST_P(ExpectContextLossNonHardenedTest, ReadPixelsNoMemoryLeakOnContextLoss)
{
    runReadPixelsNoMemoryLeakOnContextLossTest();
}

// Verifies that readPixels into a PBO explicitly marks the device lost on a reset on
// non-hardened, non-WebGL contexts, preventing subsequent PBO maps on both main and shared
// contexts.
TEST_P(ExpectContextLossNonHardenedTest, ReadPixelsPBOMarksDeviceLost)
{
    runReadPixelsPBOMarksDeviceLostTest();
}

// Use this to select which configurations (e.g. which renderer, which GLES major version) these
// tests should be run against.
ANGLE_INSTANTIATE_TEST(ContextLostTest,
                       WithRobustness(ES2_NULL()),
                       WithRobustness(ES2_D3D11()),
                       WithRobustness(ES3_D3D11()),
                       WithRobustness(ES2_VULKAN()),
                       WithRobustness(ES3_VULKAN()),
                       WithRobustness(ES2_METAL()),
                       WithRobustness(ES3_METAL()));

ANGLE_INSTANTIATE_TEST(ContextLostSkipValidationTest,
                       WithRobustness(ES2_NULL()),
                       WithRobustness(ES2_D3D11()),
                       WithRobustness(ES3_D3D11()),
                       WithRobustness(ES2_VULKAN()),
                       WithRobustness(ES3_VULKAN()),
                       WithRobustness(ES2_METAL()),
                       WithRobustness(ES3_METAL()));

GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(ContextLostTestES32);
ANGLE_INSTANTIATE_TEST(ContextLostTestES32, WithRobustness(ES32_VULKAN()));

GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(ExpectContextLossTest);
ANGLE_INSTANTIATE_TEST(ExpectContextLossTest,
                       ES3_OPENGL()
                           .enable(Feature::CheckResetStatusAfterReadback)
                           .enable(Feature::LoseContextOnReadPixelsForTesting),
                       ES3_OPENGLES()
                           .enable(Feature::CheckResetStatusAfterReadback)
                           .enable(Feature::LoseContextOnReadPixelsForTesting));

GTEST_ALLOW_UNINSTANTIATED_PARAMETERIZED_TEST(ExpectContextLossNonHardenedTest);
ANGLE_INSTANTIATE_TEST(ExpectContextLossNonHardenedTest,
                       ES3_OPENGL()
                           .enable(Feature::CheckResetStatusAfterReadback)
                           .enable(Feature::LoseContextOnReadPixelsForTesting),
                       ES3_OPENGLES()
                           .enable(Feature::CheckResetStatusAfterReadback)
                           .enable(Feature::LoseContextOnReadPixelsForTesting));

}  // namespace angle
