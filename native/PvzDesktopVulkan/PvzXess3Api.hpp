// Private optional Intel XeSS SR API, pinned to SDK 3.0.2 headers.
// No GPU work is performed merely by loading or negotiating features.
#pragma once
#ifdef PVZ_XESS3_STUDY
#include <cstdlib>
#include <xess/xess_vk.h>
struct PvzXess3Api
{
    HMODULE mod = nullptr;
    decltype(&xessGetVersion) version = nullptr;
    decltype(&xessVKGetRequiredInstanceExtensions) instanceExt = nullptr;
    decltype(&xessVKGetRequiredDeviceExtensions) deviceExt = nullptr;
    decltype(&xessVKGetRequiredDeviceFeatures) deviceFeatures = nullptr;
    decltype(&xessVKCreateContext) create = nullptr;
    decltype(&xessGetOptimalInputResolution) inputRange = nullptr;
    decltype(&xessVKInit) init = nullptr;
    decltype(&xessVKExecute) execute = nullptr;
    decltype(&xessDestroyContext) destroy = nullptr;
    bool requested() const {
        return true;
    }
    bool load() {
        if (!requested()) return false;
        if (mod) return true;
        mod = LoadLibraryExW(L"libxess.dll", nullptr,
            LOAD_LIBRARY_SEARCH_APPLICATION_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32);
        if (!mod) {
            fprintf(stderr, "PVZ_XESS3 unavailable: official libxess.dll or dependency not loaded (%lu)\n", GetLastError());
            return false;
        }
#define PVZ_LOAD(field,name) field = reinterpret_cast<decltype(field)>(GetProcAddress(mod, #name)); if (!field) { fprintf(stderr, "PVZ_XESS3 missing export " #name "\n"); FreeLibrary(mod); mod=nullptr; return false; }
        PVZ_LOAD(version,xessGetVersion);
        PVZ_LOAD(instanceExt,xessVKGetRequiredInstanceExtensions);
        PVZ_LOAD(deviceExt,xessVKGetRequiredDeviceExtensions);
        PVZ_LOAD(deviceFeatures,xessVKGetRequiredDeviceFeatures);
        PVZ_LOAD(create,xessVKCreateContext);
        PVZ_LOAD(inputRange,xessGetOptimalInputResolution);
        PVZ_LOAD(init,xessVKInit);
        PVZ_LOAD(execute,xessVKExecute);
        PVZ_LOAD(destroy,xessDestroyContext);
#undef PVZ_LOAD
        xess_version_t v{};
        if(version(&v)!=XESS_RESULT_SUCCESS||v.major!=3||v.minor!=0||v.patch!=2){FreeLibrary(mod);mod=nullptr;return false;}
        return true;
    }
};
static PvzXess3Api pvzXess3;
#endif
