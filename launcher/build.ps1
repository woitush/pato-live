param(
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$ModZip,
    [Parameter(Mandatory)][string]$BuildDir,
    [Parameter(Mandatory)][string]$Zip
)
$ErrorActionPreference = 'Stop'
if ((Get-FileHash -LiteralPath $ModZip).Hash -ne '5a4a3809d2e95eda2407b1cc77ecde912a9f7ce7a8b710446b2c67a6a896890a') {
    throw 'Unexpected Telemachus archive'
}
$repo = Split-Path $PSScriptRoot
$dist = Join-Path $BuildDir 'dist'
& $Python -I (Join-Path $repo 'tools/check_public_media.py') (Join-Path $repo 'pato/web')
if ($LASTEXITCODE) { throw 'Public media check failed' }
New-Item $BuildDir -ItemType Directory -Force | Out-Null
$nvx = & $Python -c "from pathlib import Path; import autobahn; print(Path(autobahn.__file__).parent / 'nvx')"
if ($LASTEXITCODE) { throw 'Autobahn package missing' }
$twisted = & $Python -c "from pathlib import Path; import twisted; print(Path(twisted.__file__).parent)"
if ($LASTEXITCODE) { throw 'Twisted package missing' }
$pluginFiles = @('--add-data', "$twisted/__init__.py;twisted",
                 '--add-data', "$twisted/plugins/__init__.py;twisted/plugins",
                 '--add-data', "$twisted/plugins/twisted_core.py;twisted/plugins",
                 '--hidden-import', 'twisted.plugins.twisted_core')
$launcherFiles = @('--icon', "$PSScriptRoot/assets/pato.ico",
                   '--add-data', "$PSScriptRoot/assets;assets",
                   '--add-data', "$PSScriptRoot/components.json;.")
& $Python -m PyInstaller --noconfirm --clean --onedir --windowed --name PATO @pluginFiles @launcherFiles --paths $repo --paths "$repo/collector" --add-data "$repo/pato/web;pato/web" --add-data "$repo/pato/migrations;pato/migrations" --add-data "$repo/pato/newsroom;pato/newsroom" --add-data "$nvx/_utf8validator.c;autobahn/nvx" --add-data "$nvx/_xormasker.c;autobahn/nvx" --collect-submodules uvicorn --collect-data certifi --collect-data tzdata --copy-metadata magic-wormhole --copy-metadata autobahn --hidden-import twisted.internet.selectreactor --exclude-module wormhole_mailbox_server --exclude-module wormhole_transit_relay --distpath $dist --workpath "$BuildDir/cache" --specpath $BuildDir "$PSScriptRoot/main.py"
if ($LASTEXITCODE) { throw 'PyInstaller failed' }
$bundle = Join-Path $dist 'PATO'
$version = & $Python (Join-Path $repo 'collector/collect.py') --version
if ($LASTEXITCODE -ne 0 -or -not $version) { throw 'Could not read the PATO release version' }
Set-Content -LiteralPath "$bundle/PATO-VERSION.txt" -Value $version -Encoding ASCII
Copy-Item -LiteralPath (Join-Path $repo 'NOTICE.md') -Destination $bundle -Force
Copy-Item -LiteralPath $ModZip -Destination "$bundle/Telemachus-1.12.0.zip" -Force
Copy-Item -LiteralPath "$PSScriptRoot/START.txt" -Destination $bundle -Force
Copy-Item -LiteralPath "$repo/LICENSE" -Destination $bundle -Force
$licenses = New-Item "$bundle/licenses" -ItemType Directory -Force
$env:PATO_BUILD_LICENSES = $licenses.FullName
& $Python "$PSScriptRoot/licenses.py"
if ($LASTEXITCODE) { throw 'License inventory failed' }
Add-Type -AssemblyName System.IO.Compression.FileSystem
$temporary = "$Zip.$([guid]::NewGuid()).tmp"
[IO.Compression.ZipFile]::CreateFromDirectory($bundle, $temporary)
& $Python -I (Join-Path $repo 'tools/check_public_media.py') $temporary --zip
if ($LASTEXITCODE) { throw 'Release media check failed' }
Move-Item -LiteralPath $temporary -Destination $Zip -Force

