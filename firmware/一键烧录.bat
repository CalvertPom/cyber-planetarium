@echo off
chcp 936 >nul 2>nul
setlocal
title 星球 Planetarium - 一键烧录
echo ============================================
echo   星球 · 分棱镜星图观测台  一键烧录
echo   ESP32-S3-N16R8 + ST7789 240x240
echo ============================================
echo.
set "PORT=COM3"
set /p "PORT=请输入板子的 COM 口（直接回车用 COM3）："
echo.
echo [1/1] 正在烧录整片 16MB 镜像到 %PORT%，约 1 分钟……
"%~dp0esptool.exe" --chip esp32s3 --port %PORT% --baud 460800 --before default_reset --after hard_reset write_flash --flash_mode dio --flash_size 16MB --flash_freq 80m 0x0 "%~dp0planetarium-merged-16MB.bin"
if errorlevel 1 (
  echo.
  echo [失败] 烧录没成功：确认板子插好、用的是能传数据的 Type-C 线、COM 口填对了。
  pause
  exit /b 1
)
echo.
echo 完成！板子重启后：
echo   手机连 WiFi 热点 Planetarium（无密码）
echo   浏览器打开 http://192.168.4.1
echo   纯黑背景经分棱镜即透明，只有星球与下方的名字
echo   切换 地球 / 火星 / 土星 / 月球，滑杆放大缩小
echo   默认整帧水平镜像补偿，字在棱镜里看是正的
echo   球被压扁/偏位：网页「棱镜几何校准」两条滑杆实时调
echo   BOOT 键：短按切下一颗星球，长按开关自转
echo.
pause
