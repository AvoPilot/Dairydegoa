# Simple offline viewer for Windows without Python. Serves this folder on http://localhost:8085/
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$mime = @{'.html'='text/html; charset=utf-8';'.js'='text/javascript';'.css'='text/css';'.json'='application/json';'.png'='image/png';'.jpg'='image/jpeg';'.webp'='image/webp';'.woff2'='font/woff2';'.svg'='image/svg+xml'}
$l = New-Object System.Net.HttpListener
$l.Prefixes.Add('http://localhost:8085/')
$l.Start()
Write-Host 'Dairy de Goa viewer running on http://localhost:8085/  (close this window to stop)'
while ($l.IsListening) {
  $c = $l.GetContext(); $p = [Uri]::UnescapeDataString($c.Request.Url.AbsolutePath).TrimStart('/')
  if ($p -eq '') { $p = 'index.html' }
  $f = [IO.Path]::GetFullPath((Join-Path $root $p))
  $blocked = $p -match '^(private|\.)' -or $p -match '\.(py|ps1|bat|txt)$'
  if (-not $f.StartsWith($root) -or $blocked -or -not (Test-Path $f -PathType Leaf)) { $c.Response.StatusCode = 404; $c.Response.Close(); continue }
  $b = [IO.File]::ReadAllBytes($f); $e = [IO.Path]::GetExtension($f).ToLower()
  $c.Response.ContentType = $(if ($mime[$e]) { $mime[$e] } else { 'application/octet-stream' })
  $c.Response.ContentLength64 = $b.Length; $c.Response.OutputStream.Write($b, 0, $b.Length); $c.Response.Close()
}
