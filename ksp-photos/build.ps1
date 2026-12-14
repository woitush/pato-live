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
    'UnityEngine.ScreenCaptureModule', 'UnityEngine.ImageConversionModule', 'UnityEngine.UI')
$arguments = $references | ForEach-Object { '/reference:' + (Join-Path $managed "$_.dll") }
$output = '/out:' + (Join-Path $dest 'PatoFlightPhotos.dll')
$sources = @('PatoFlightPhotos.cs', 'PatoFlightPlan.cs', 'FlightDynamics.cs', 'FlightPlanJson.cs', 'PatoIdentity.cs', 'PatoScanCoverage.cs') |
    ForEach-Object { Join-Path $PSScriptRoot $_ }
& $compiler /nologo /target:library /optimize+ $output @arguments @sources
if ($LASTEXITCODE -ne 0) { throw 'Could not compile the KSP add-on.' }
