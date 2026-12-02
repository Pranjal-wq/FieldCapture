# Build helper: JDK 21 + Gradle 8.14.1 from $env:FC_TOOLS (default C:\Users\pipes\gradle-dl). See README.
# Usage: .\build-android.ps1 assembleDebug   |   .\build-android.ps1 testDebugUnitTest
$t = if ($env:FC_TOOLS) { $env:FC_TOOLS } else { "C:\Users\pipes\gradle-dl" }
$env:JAVA_HOME = (Get-ChildItem $t -Directory -Filter "jdk-*")[0].FullName
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
Set-Location "$PSScriptRoot\android"
& "$t\gradle-8.14.1\bin\gradle.bat" @args --console=plain
