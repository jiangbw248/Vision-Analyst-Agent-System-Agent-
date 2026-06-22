@echo off
echo ============================================
echo Vision Agent v4 - Multi-Expert System
echo Port: 8010
echo Requires: OpenAI-compatible API key
echo ============================================
cd /d "%~dp0v4_upgrade"
E:\anconda\envs_dirs\torch\python.exe main.py
pause
