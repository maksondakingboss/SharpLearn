#!/usr/bin/env bash
# Запуск на Linux/macOS (например, в твоей Ubuntu VM): ./start.sh
cd "$(dirname "$0")"
if ! command -v dotnet >/dev/null; then
  echo "Не найден .NET SDK. Установи .NET 10 SDK: https://dotnet.microsoft.com/download"
  exit 1
fi
echo "Запускаю SharpLearn... Открой http://localhost:5080"
dotnet run -c Release -- --no-browser "$@"
