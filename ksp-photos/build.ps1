param(
    [Parameter(Mandatory)][string]$KspFolder,
    [Parameter(Mandatory)][string]$PackageFolder
)
$ErrorActionPreference = 'Stop'
$managed = Join-Path (Resolve-Path -LiteralPath $KspFolder) 'KSP_x64_Data/Managed'
$compiler = Join-Path $env:SystemRoot 'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
$dest = Join-Path $PackageFolder 'GameData/PatoFlightPhotos/Plugins'
New-Item -ItemType Directory -Path $dest -Force | Out-Null
$references = @('Assembly-CSharp', 'UnityEngine.CoreModule', 'UnityEngine.JSONSerializeModule',
    'UnityEngine.ScreenCaptureModule', 'UnityEngine.ImageConversionModule')
$arguments = $references | ForEach-Object { '/reference:' + (Join-Path $managed "$_.dll") }
$output = '/out:' + (Join-Path $dest 'PatoFlightPhotos.dll')
$source = Join-Path $PSScriptRoot 'PatoFlightPhotos.cs'
& $compiler /nologo /target:library /optimize+ $output @arguments $source
if ($LASTEXITCODE -ne 0) { throw 'Could not compile the KSP add-on.' }
