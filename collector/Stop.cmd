@echo off
cd /d "%~dp0"
type nul > config.stop
echo Stop requested. The collector exits within a second.
