# 原版草坪坐标与 HUD 画布坐标（可选）

原版算法的逻辑草坪坐标、NEXT 当前原生草坪坐标、HUD 画布像素坐标是三个不同的域。原版草坪横坐标可通过 `--original-lawn-coordinates` 映射；它不应自动改变屏幕 HUD。显式启用 `--original-lawn-hud --original-lawn-coordinates --script-hud --exact-sync` 可在当前同步帧读取真实 Board 平移、渲染比例和窗口画布变换。`AvZNext::OriginalLawnToHud(x,y)` 转换格源文字位置；`AvZNext::OriginalLawnHudRect(...)` 转换格源矩形的两端。字面屏幕位置（如原版计数器固定在屏幕原点）直接传给 `APainter`，不经过逻辑坐标转换。

`source_map.py --original-hud-map` 仅对已核验的 LiangYi 完整源文件组和四条明确调用实施转换；其他代码、原始源文件和普通 HUD 不变。实际鼠标、种植及炮目标不通过此 HUD 变换。

验证：实际 800×480 默认 framebuffer 两种矩形的实际像素边界均在期望位置 1px 内；1280×720 和 1024×768 独立完整尺寸 MonoGame RenderTarget 也均在 1px 内，包含横向/纵向留边。当前云端 SDL offscreen 驱动的高分辨率默认 framebuffer 读回存在独立可复现的截断，高尺寸测试不等于实窗 GPU 验证；未更改生产渲染器，真实桌面多尺寸复核仍待进行。原版 LiangYi 完整源组 C++20/23 编译链接通过，不表示已实际执行第三方脚本。
