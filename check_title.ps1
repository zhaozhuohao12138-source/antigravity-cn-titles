$ErrorActionPreference = 'Stop'

$CJK_RE = [regex]'[\u4e00-\u9fff]'
$StateFile = Join-Path ([System.IO.Path]::GetTempPath()) 'auto_chinese_title_seen.json'
$MaxStateEntries = 200
$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Emit-Json([hashtable]$Obj) {
    $json = ($Obj | ConvertTo-Json -Compress)
    $bytes = $Utf8NoBom.GetBytes($json)
    $stdout = [Console]::OpenStandardOutput()
    $stdout.Write($bytes, 0, $bytes.Length)
    $stdout.Flush()
}

function Has-Chinese([string]$Text) {
    if ([string]::IsNullOrEmpty($Text)) { return $false }
    return $CJK_RE.IsMatch($Text)
}

function Get-PbtxtPath([string]$Cid) {
    return (Join-Path $HOME ".gemini\antigravity\annotations\$Cid.pbtxt")
}

function Decode-ProtoEscapes([string]$Raw) {
    if ($Raw -notmatch '\\') { return $Raw }
    $bytes = New-Object System.Collections.Generic.List[byte]
    $i = 0
    while ($i -lt $Raw.Length) {
        if ($Raw[$i] -eq '\' -and ($i + 1) -lt $Raw.Length) {
            if ($i + 3 -lt $Raw.Length -and $Raw.Substring($i + 1, 3) -match '^[0-7]{3}$') {
                $bytes.Add([Convert]::ToByte($Raw.Substring($i + 1, 3), 8))
                $i += 4
                continue
            }
            $next = $Raw[$i + 1]
            switch ($next) {
                'n' { $bytes.Add(10); $i += 2; continue }
                'r' { $bytes.Add(13); $i += 2; continue }
                't' { $bytes.Add(9); $i += 2; continue }
                '\' { $bytes.Add(92); $i += 2; continue }
                '"' { $bytes.Add(34); $i += 2; continue }
                default {
                    foreach ($b in $Utf8NoBom.GetBytes([string]$next)) { $bytes.Add($b) }
                    $i += 2
                    continue
                }
            }
        }
        foreach ($b in $Utf8NoBom.GetBytes([string]$Raw[$i])) { $bytes.Add($b) }
        $i++
    }
    return $Utf8NoBom.GetString($bytes.ToArray())
}

function Get-TitleFromPbtxt([string]$Cid) {
    $p = Get-PbtxtPath $Cid
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { return '' }
    $content = [System.IO.File]::ReadAllText($p, $Utf8NoBom)
    $m = [regex]::Match($content, 'title\s*:\s*"((?:\\.|[^"\\])*)"')
    if (-not $m.Success) { return '' }
    return (Decode-ProtoEscapes $m.Groups[1].Value)
}

function Get-ConversationViaApi([string]$Cid) {
    $addr = [string]$env:ANTIGRAVITY_LS_ADDRESS
    $token = [string]$env:ANTIGRAVITY_CSRF_TOKEN
    if ([string]::IsNullOrWhiteSpace($addr) -or [string]::IsNullOrWhiteSpace($token)) { return $null }
    $headers = @{
        'Content-Type' = 'application/json'
        'Connect-Protocol-Version' = '1'
        'x-antigravity-csrf-token' = $token.Trim()
    }
    $bodyBytes = $Utf8NoBom.GetBytes((@{ conversationId = $Cid } | ConvertTo-Json -Compress))
    $req = [System.Net.HttpWebRequest]::Create("http://$($addr.Trim())/product.v1.ConversationService/GetConversation")
    $req.Method = 'POST'
    $req.Timeout = 2000
    foreach ($k in $headers.Keys) {
        if ($k -eq 'Content-Type') { $req.ContentType = $headers[$k] }
        else { $req.Headers[$k] = $headers[$k] }
    }
    $stream = $req.GetRequestStream()
    $stream.Write($bodyBytes, 0, $bodyBytes.Length)
    $stream.Close()
    $resp = $req.GetResponse()
    $sr = New-Object System.IO.StreamReader($resp.GetResponseStream(), $Utf8NoBom)
    $txt = $sr.ReadToEnd()
    $sr.Close()
    $resp.Close()
    return ($txt | ConvertFrom-Json)
}

function Is-UserConversationLocal([string]$Cid, $Payload) {
    $lui = [string]$Payload.lastUserInput
    if (-not [string]::IsNullOrWhiteSpace($lui)) { return $true }
    if (Test-Path -LiteralPath (Get-PbtxtPath $Cid) -PathType Leaf) { return $true }
    $tp = ([string]$Payload.transcriptPath).Trim()
    if (-not [string]::IsNullOrWhiteSpace($tp) -and (Test-Path -LiteralPath $tp -PathType Leaf)) {
        try {
            $sr = New-Object System.IO.StreamReader($tp, $Utf8NoBom)
            $firstLine = $sr.ReadLine()
            $sr.Close()
            if ($firstLine -and $firstLine.Contains('"USER_EXPLICIT"')) { return $true }
        } catch {}
    }
    return $false
}

function Test-AlreadyPrompted([string]$Cid, [string]$Title) {
    $data = @{}
    if (Test-Path -LiteralPath $StateFile -PathType Leaf) {
        try {
            $raw = [System.IO.File]::ReadAllText($StateFile, $Utf8NoBom)
            if (-not [string]::IsNullOrWhiteSpace($raw)) {
                $obj = $raw | ConvertFrom-Json
                foreach ($prop in $obj.PSObject.Properties) {
                    $data[$prop.Name] = [string]$prop.Value
                }
            }
        } catch {
            $data = @{}
        }
    }

    if ($data.ContainsKey($Cid) -and $data[$Cid] -eq $Title) {
        return $true
    }

    $data[$Cid] = $Title
    if ($data.Count -gt $MaxStateEntries) {
        $trimmed = @{}
        $keys = @($data.Keys) | Select-Object -Last $MaxStateEntries
        foreach ($k in $keys) { $trimmed[$k] = $data[$k] }
        $data = $trimmed
    }
    try {
        [System.IO.File]::WriteAllText($StateFile, ($data | ConvertTo-Json -Compress), $Utf8NoBom)
    } catch {}
    return $false
}

try {
    $stdinReader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), $Utf8NoBom)
    $rawInput = $stdinReader.ReadToEnd()
    if ([string]::IsNullOrWhiteSpace($rawInput)) {
        Emit-Json @{}
        exit 0
    }
    $payload = $rawInput | ConvertFrom-Json
} catch {
    Emit-Json @{}
    exit 0
}

if ($payload.continuationActive -eq $true) {
    Emit-Json @{}
    exit 0
}

if ([string]$payload.terminationReason -ne 'NO_TOOL_CALL') {
    Emit-Json @{}
    exit 0
}

$cid = ([string]$payload.conversationId).Trim()
if ([string]::IsNullOrEmpty($cid)) {
    Emit-Json @{}
    exit 0
}

$title = ''
try {
    $conv = Get-ConversationViaApi $cid
    if ($null -ne $conv) {
        if ($conv.metadata -and -not [string]::IsNullOrEmpty([string]$conv.metadata.parentConversationId)) {
            Emit-Json @{}
            exit 0
        }
        if ($conv.annotations) {
            $title = [string]$conv.annotations.title
        }
    } else {
        if (-not (Is-UserConversationLocal $cid $payload)) {
            Emit-Json @{}
            exit 0
        }
        $title = Get-TitleFromPbtxt $cid
    }
} catch {
    try {
        if (-not (Is-UserConversationLocal $cid $payload)) {
            Emit-Json @{}
            exit 0
        }
        $title = Get-TitleFromPbtxt $cid
    } catch {
        Emit-Json @{}
        exit 0
    }
}

if (Has-Chinese $title) {
    Emit-Json @{}
    exit 0
}

if (Test-AlreadyPrompted $cid $title) {
    Emit-Json @{}
    exit 0
}

$escapedTitle = "'" + $title + "'"
$reason = "当前对话的左侧任务标题（annotations.title）尚未设置为中文（当前值为 $escapedTitle）。请立即调用本地 ConversationService/UpdateConversation 接口（参考 conversations skill，使用环境变量 ANTIGRAVITY_LS_ADDRESS、ANTIGRAVITY_CSRF_TOKEN 和 ANTIGRAVITY_CONVERSATION_ID），将 annotations.title 更新为 4~12 个汉字的简短中文任务名称（概括本次对话主题）。更新完成后无需向用户解释标题修改过程，直接结束本轮即可。"

Emit-Json @{
    decision = 'continue'
    reason = $reason
}
