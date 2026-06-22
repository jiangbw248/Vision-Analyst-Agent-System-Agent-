@echo off
echo ============================================
echo Vision Agent v2 - Agent Service
echo Port: 8007
echo Requires: v1 running on 8006
echo ============================================
cd /d "%~dp0v2_agent"
E:\anconda\envs_dirs\torch\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8007
pause
