$ErrorActionPreference="Stop"
Add-Type -AssemblyName System.Speech
$chapters = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'lines.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $cn = $voice.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'zh-CN' } | Select-Object -First 1
    if (!$cn) {throw 'No offline Mandarin SAPI voice available'}
    $voice.SelectVoice($cn.VoiceInfo.Name)
    Write-Output $voice.Voice.Name
    $voice.Rate=1
    $voice.Volume=96
    $idx=0
    foreach ($chapter in $chapters) {
        foreach ($part in $chapter) {
            $wav=Join-Path $PSScriptRoot ('speech_{0:D2}.wav' -f $idx)
            $voice.SetOutputToWaveFile($wav)
            $voice.Speak([string]$part[1])
            $voice.SetOutputToNull()
            $idx++
        }
    }
    Write-Output "Saved $idx narration clips."
} finally {
    $voice.Dispose()
}
