@echo off
chcp 65001 >nul
set "BAT=%~f0"
powershell -NoProfile -Command "$s=[IO.File]::ReadAllText($env:BAT,[Text.Encoding]::UTF8); iex $s.Substring($s.LastIndexOf('#PS#'))"
pause
exit /b
#PS#
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
try {
  $nguon = Join-Path (Split-Path $env:BAT) 'BoTool.extension'
  if (-not (Test-Path $nguon)) { throw 'Không thấy BoTool.extension. Hãy giải nén cả file zip rồi bấm lại.' }
  if (Get-Process Revit -ErrorAction SilentlyContinue) { throw 'Revit đang mở. Đóng Revit rồi bấm lại.' }

  function Tim-CLI {
    $c = Get-Command pyrevit -ErrorAction SilentlyContinue
    if ($c) { return $c.Source }
    foreach ($p in "$env:APPDATA\pyRevit-Master\bin\pyrevit.exe", "$env:ProgramData\pyRevit-Master\bin\pyrevit.exe", "$env:ProgramFiles\pyRevit-Master\bin\pyrevit.exe") {
      if (Test-Path $p) { return $p }
    }
  }

  $cli = Tim-CLI
  if (-not $cli) {
    Write-Host '1/3 Đang tải pyRevit từ trang phát hành chính thức (khoảng 80 MB)...'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $ProgressPreference = 'SilentlyContinue'
    $bo = (Invoke-RestMethod 'https://api.github.com/repos/pyrevitlabs/pyRevit/releases/latest' -Headers @{'User-Agent'='BoToolRevit'}).assets |
      Where-Object { $_.name -match '^pyRevit_[0-9.]+_signed\.exe$' } | Select-Object -First 1
    if (-not $bo) { throw 'Không tìm thấy bộ cài pyRevit. Cài tay theo HuongDan.txt.' }
    $file = Join-Path $env:TEMP $bo.name
    Invoke-WebRequest $bo.browser_download_url -OutFile $file -UseBasicParsing
    $ky = Get-AuthenticodeSignature $file
    if ($ky.Status -ne 'Valid' -or $ky.SignerCertificate.Subject -notmatch 'Couffin|pyRevit') { throw "Chữ ký số của bộ cài không đúng, không chạy: $file" }
    Write-Host '    Cửa sổ cài pyRevit sẽ mở ra, bạn bấm Next cho đến khi xong.'
    Start-Process $file -Wait
    $cli = Tim-CLI
    if (-not $cli) { throw 'Chưa thấy pyRevit sau khi cài. Khởi động lại máy rồi bấm lại file này.' }
  } else { Write-Host '1/3 Máy đã có pyRevit.' }

  Write-Host '2/3 Đang chép bộ tool...'
  $dich = if (Test-Path 'D:\') { 'D:\BoToolRevit' } else { Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'BoToolRevit' }
  $moi = Join-Path $dich 'BoTool.extension'
  if ([IO.Path]::GetFullPath($nguon) -ne [IO.Path]::GetFullPath($moi)) {
    New-Item -ItemType Directory -Force $dich | Out-Null
    if (Test-Path $moi) {
      New-Item -ItemType Directory -Force (Join-Path $dich '_to_delete') | Out-Null
      Move-Item $moi (Join-Path $dich ('_to_delete\BoTool_' + (Get-Date -Format yyyyMMdd_HHmmss)))
    }
    Copy-Item $nguon $moi -Recurse
  }

  Write-Host '3/3 Đang nối bộ tool với pyRevit...'
  & $cli extensions paths add $dich
  if ($LASTEXITCODE) { throw 'Không thêm được thư mục vào pyRevit. Làm tay bước 3 trong HuongDan.txt.' }
  & $cli attach master default --installed
  if ($LASTEXITCODE) { Write-Host '    Chưa tự gắn được vào Revit. Mở pyRevit một lần rồi thử lại.' }

  Write-Host "XONG. Bộ tool ở $dich. Mở Revit, nếu được hỏi thì chọn Always Load, rồi vào tab BoTool."
} catch {
  Write-Host ('CHƯA CÀI XONG: ' + $_.Exception.Message) -ForegroundColor Yellow
}
