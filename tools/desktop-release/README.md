# Resource-free desktop release

Build from a clean checkout with .NET SDK 10.0.405 and an empty publish directory. Do **not** put Content in the checkout or publish output. For Windows vendor support, follow the pinned build in native/PvzDesktopVulkan/README.md first and confirm the resulting mgruntime.dll is used. The release does not redistribute vendor SDK DLLs or any original game assets. Linux uses stock Vulkan.

    dotnet publish Lawn_PCVK -c Release -r win-x64 --self-contained true -p:DebugType=None -p:DebugSymbols=false -o /empty/path/win
    python3 tools/desktop-release/package.py win-x64 /empty/path/win /path/to/nuget/packages /new/output
    dotnet publish Lawn_PCVK -c Release -r linux-x64 --self-contained true -p:DebugType=None -p:DebugSymbols=false -o /empty/path/linux
    python3 tools/desktop-release/package.py linux-x64 /empty/path/linux /path/to/nuget/packages /new/output

Verify project and third-party notices, compare the Windows runtime to its source-built input, and inspect the finished archive. Launch the packaged executable without Content to check the prompt and separately with matching GL resources to check startup; never copy the private smoke-test directory into an archive.
