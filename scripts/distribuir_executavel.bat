@echo off
chcp 65001 >nul
rem Copia o exe de Producao de dist\ para as pastas da rede.
rem Uso:  scripts\distribuir_executavel.bat   (depois de scripts\gerar_executavel.bat producao)
rem Antes de substituir, guarda o exe atual de cada pasta como
rem "Abertura de Chamados (anterior).exe", para poder voltar atras.
rem O exe de Testes nao entra aqui: ele vai so para Executaveis\Testes.
setlocal
cd /d "%~dp0.."

set "EXE=Abertura de Chamados.exe"
set "ANTERIOR=Abertura de Chamados (anterior).exe"

if not exist "dist\%EXE%" (
    echo Nao achei dist\%EXE%. Gere antes com: scripts\gerar_executavel.bat producao
    exit /b 1
)

rem "Padronizacao" tem acento: o for acha a pasta sem depender da codificacao deste arquivo.
set "PASTA_EQUIPE="
for /d %%D in ("Z:\Biblioteca\Padroniza*o") do set "PASTA_EQUIPE=%%~fD\Cadari\Executaveis"
set "PASTA_DESENVOLVIMENTO=Z:\Desenvolvimento\Executaveis"

set "FALHOU="
call :copiar "%PASTA_EQUIPE%"
call :copiar "%PASTA_DESENVOLVIMENTO%"

echo.
if defined FALHOU (
    echo Alguma copia falhou. Se alguem estiver com o programa aberto pela rede, peca para fechar e rode de novo.
    exit /b 1
)
echo Pronto. Para voltar atras, apague o "%EXE%" da pasta e renomeie o "%ANTERIOR%" para "%EXE%".
exit /b 0


:copiar
if "%~1"=="" (
    echo [ERRO] Pasta Z:\Biblioteca\Padronizacao nao encontrada. O Z: esta conectado?
    set "FALHOU=1"
    exit /b 1
)
if not exist "%~1\" (
    echo [ERRO] Pasta nao encontrada: %~1
    set "FALHOU=1"
    exit /b 1
)
rem Ja esta com este exe (por exemplo, ao rodar de novo): nao mexe, para nao perder o anterior.
if exist "%~1\%EXE%" fc /b "dist\%EXE%" "%~1\%EXE%" >nul 2>&1 && (
    echo [OK] %~1 ja esta com este exe
    exit /b 0
)
if exist "%~1\%EXE%" (
    copy /y "%~1\%EXE%" "%~1\%ANTERIOR%" >nul || (
        echo [ERRO] Nao consegui guardar o exe anterior em %~1
        set "FALHOU=1"
        exit /b 1
    )
)
copy /y "dist\%EXE%" "%~1\%EXE%" >nul || (
    echo [ERRO] Nao consegui copiar para %~1
    set "FALHOU=1"
    exit /b 1
)
echo [OK] %~1\%EXE%
exit /b 0
