//
// Copyright 2026 The ANGLE Project Authors. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.
//

// ShareGroup_unittest.cpp: Unit tests for egl::ContextMap.

#include <gtest/gtest.h>

#include <array>
#include <atomic>
#include <cstdint>
#include <limits>
#include <thread>

#include "libANGLE/ShareGroup.h"

namespace
{

using egl::ContextMap;

gl::Context *MakePlaceholderContext(GLuint id)
{
    return reinterpret_cast<gl::Context *>(static_cast<uintptr_t>(id));
}

// Tests empty, ID 0, fast-path, and fallback map insert, lookup, erase, and re-insertion.
TEST(ContextMapTest, FastAndFallbackLookup)
{
    ContextMap map;
    constexpr GLuint kFallbackFirst = ContextMap::kFastContextCount;
    constexpr GLuint kTotalContexts = kFallbackFirst + 64;
    constexpr GLuint kMaxId         = std::numeric_limits<GLuint>::max();

    EXPECT_TRUE(map.empty());
    EXPECT_EQ(map.find({0}), nullptr);
    EXPECT_EQ(map.find({1}), nullptr);
    EXPECT_EQ(map.find({kFallbackFirst}), nullptr);

    for (GLuint id = 1; id <= kTotalContexts; ++id)
    {
        map.insert({id}, MakePlaceholderContext(id));
    }
    map.insert({kMaxId}, MakePlaceholderContext(kMaxId));

    EXPECT_FALSE(map.empty());
    EXPECT_EQ(map.find({0}), nullptr);
    for (GLuint id = 1; id <= kTotalContexts; ++id)
    {
        EXPECT_EQ(map.find({id}), MakePlaceholderContext(id));
    }
    EXPECT_EQ(map.find({kMaxId}), MakePlaceholderContext(kMaxId));

    for (const GLuint id : std::array<GLuint, 2>{42, kFallbackFirst})
    {
        EXPECT_TRUE(map.erase({id}));
        EXPECT_EQ(map.find({id}), nullptr);
        EXPECT_FALSE(map.erase({id}));

        gl::Context *const replacement = MakePlaceholderContext(kTotalContexts + id);
        map.insert({id}, replacement);
        EXPECT_EQ(map.find({id}), replacement);
    }

    for (GLuint id = 1; id <= kTotalContexts; ++id)
    {
        EXPECT_TRUE(map.erase({id}));
        EXPECT_EQ(map.find({id}), nullptr);
    }
    EXPECT_TRUE(map.erase({kMaxId}));
    EXPECT_TRUE(map.empty());
}

// Exercises lock-free find() on 2 reader threads while the main thread repeatedly inserts and
// erases fast-path and fallback IDs to catch data races under TSan.  The writer keeps looping
// until at least one read iteration completes so reads are guaranteed to overlap with writes.
TEST(ContextMapTest, ConcurrentReadsAndMutations)
{
    ContextMap map;
    constexpr std::array<GLuint, 5> kIds = {
        1,
        128,
        ContextMap::kFastContextCount - 1,
        ContextMap::kFastContextCount,
        ContextMap::kFastContextCount + 7,
    };
    constexpr int kIterations = 2000;

    std::atomic<bool> done        = false;
    std::atomic<size_t> readLoops = 0;
    std::array<std::thread, 2> readers;
    for (std::thread &reader : readers)
    {
        reader = std::thread([&] {
            do
            {
                EXPECT_EQ(map.find({0}), nullptr);
                for (const GLuint id : kIds)
                {
                    gl::Context *const ctx = map.find({id});
                    if (ctx != nullptr)
                    {
                        EXPECT_EQ(ctx, MakePlaceholderContext(id));
                    }
                }
                readLoops.fetch_add(1, std::memory_order_relaxed);
            } while (!done.load(std::memory_order_relaxed));
        });
    }

    for (int i = 0; i < kIterations || readLoops.load(std::memory_order_relaxed) == 0; ++i)
    {
        for (const GLuint id : kIds)
        {
            map.insert({id}, MakePlaceholderContext(id));
        }
        for (const GLuint id : kIds)
        {
            EXPECT_TRUE(map.erase({id}));
        }
    }

    done.store(true, std::memory_order_relaxed);
    for (std::thread &reader : readers)
    {
        reader.join();
    }

    EXPECT_GT(readLoops.load(std::memory_order_relaxed), 0u);
    EXPECT_TRUE(map.empty());
}

}  // namespace
