$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $cli = Join-Path $PSScriptRoot '.tools\arduino-cli\arduino-cli.exe'
    $config = Join-Path $PSScriptRoot 'arduino-cli.yaml'
    $fqbn = 'esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,PSRAM=disabled,FlashSize=8M'
    & $cli --config-file $config compile --fqbn $fqbn --warnings all --build-path (Join-Path $PSScriptRoot 'build\diagnostico') (Join-Path $PSScriptRoot 'firmware\diagnostico')
    if ($LASTEXITCODE -ne 0) { throw 'A compilacao falhou.' }
} finally {
    Pop-Location
}
