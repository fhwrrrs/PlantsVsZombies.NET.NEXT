#include <SDL.h>
#include <SDL_vulkan.h>
#include <android/log.h>
#include <atomic>

using Runner = int (*)();
extern "C" void MGG_AndroidSurfaceBounds(int*, int*, int*, int*, int*, int*);
namespace {
std::atomic<Runner> entry{nullptr};
std::atomic_flag running = ATOMIC_FLAG_INIT;
struct RunningGuard {
    ~RunningGuard() { running.clear(std::memory_order_release); }
};
struct SdlGuard {
    ~SdlGuard() { SDL_Quit(); }
};
struct VulkanLoaderGuard {
    ~VulkanLoaderGuard() { SDL_Vulkan_UnloadLibrary(); }
};
void LogSdlError(const char* operation) {
    __android_log_print(ANDROID_LOG_ERROR, "PvZVulkan", "%s: %s", operation, SDL_GetError());
}
}
extern "C" __attribute__((visibility("default"))) void Pvz_AndroidSurfaceBounds(
    int* width, int* height, int* left, int* top, int* right, int* bottom) {
    MGG_AndroidSurfaceBounds(width, height, left, top, right, bottom);
}
extern "C" __attribute__((visibility("default"))) int Pvz_RegisterRunner(Runner fn) {
    if (!fn) return 0;
    entry.store(fn, std::memory_order_release);
    return 1;
}
extern "C" __attribute__((visibility("default"))) int SDL_main(int argc, char** argv) {
    (void)argc; (void)argv;
    if (running.test_and_set(std::memory_order_acquire)) return 5;
    RunningGuard runningGuard;
    const auto run = entry.load(std::memory_order_acquire);
    if (!run) return 2;
    SDL_SetHint(SDL_HINT_ORIENTATIONS, "LandscapeLeft LandscapeRight");
    SDL_SetHint(SDL_HINT_TOUCH_MOUSE_EVENTS, "1");
    if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_EVENTS | SDL_INIT_JOYSTICK |
                 SDL_INIT_GAMECONTROLLER | SDL_INIT_HAPTIC) != 0) {
        LogSdlError("SDL initialization");
        return 3;
    }
    SdlGuard sdlGuard;
    if (SDL_Vulkan_LoadLibrary(nullptr) != 0) {
        LogSdlError("Vulkan loader");
        return 4;
    }
    VulkanLoaderGuard vulkanGuard;
    return run();
}
