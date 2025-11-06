@echo off
REM Altere o caminho para o seu script Python, se necessário
set SCRIPT_NAME=app_gestao.py

echo Iniciando o Dashboard de Vencimentos...
echo.

REM O comando principal para rodar o Streamlit
streamlit run %SCRIPT_NAME%

pause