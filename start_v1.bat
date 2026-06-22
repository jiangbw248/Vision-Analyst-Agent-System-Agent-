@echo off
echo ============================================
echo Vision Agent v1 - BLIP VQA Service
echo Port: 8006
echo ============================================
cd /d "%~dp0v1_blip_vqa"
E:\anconda\envs_dirs\torch\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8006
pause
