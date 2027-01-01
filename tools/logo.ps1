# Erzeugt art/logo.svg und daraus das Programmsymbol art/app.ico (mit dem vorinstallierten Edge).
# Nur noetig, wenn das Logo geaendert wurde.
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot

$outer = 'M966 81 C1030 81 1690 450 1733 523 C1775 596 1775 1336 1733 1409 C1690 1482 1030 1851 966 1851 C902 1851 242 1482 199 1409 C157 1336 157 596 199 523 C242 450 902 81 966 81 Z'
$inner = 'M966 523 C998 523 1328 714 1349 744 C1371 778 1371 1153 1349 1187 C1328 1218 998 1409 966 1409 C934 1409 604 1218 583 1187 C561 1153 561 778 583 744 C604 714 934 523 966 523 Z'

# Links: das fruehere Gruen in dunklem Rot, Braun bleibt. Rechts: ein Faecher in Blutrot.
$segments = @(
    @('#8b1a23', '966,0 0,0 0,408'),
    @('#79573a', '0,408 0,1524'),
    @('#4e4033', '0,1524 0,1932 966,1932'),
    @('#c4141f', '1524,0 966,0'),
    @('#8a0303', '1932,408 1932,0 1524,0'),
    @('#ad0c16', '1932,966 1932,408'),
    @('#6a0208', '1932,1524 1932,966'),
    @('#97060f', '1524,1932 1932,1932 1932,1524'),
    @('#520005', '966,1932 1524,1932')
)
$body = ($segments | ForEach-Object { "<polygon points=`"966,966 $($_[1])`" fill=`"$($_[0])`"/>" }) -join "`n    "

$svg = @"
<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="66 66 1800 1800">
  <defs>
    <clipPath id="outer"><path d="$outer"/></clipPath>
    <clipPath id="inner"><path d="$inner"/></clipPath>
  </defs>
  <g clip-path="url(#outer)" shape-rendering="geometricPrecision">
    $body
  </g>
  <g clip-path="url(#inner)">
    <polygon points="966,523 1349,744 966,966 583,744" fill="#ffffff"/>
    <polygon points="583,744 966,966 966,1409 583,1187" fill="#d6d2d0"/>
    <polygon points="966,966 1349,744 1349,1187 966,1409" fill="#e0e0e0"/>
  </g>
</svg>
"@
$svgPath = Join-Path $root 'art\logo.svg'
[IO.File]::WriteAllText($svgPath, $svg)

$edge = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
$work = Join-Path ([IO.Path]::GetTempPath()) "bloodlauncher-logo-$PID"
New-Item -ItemType Directory -Force $work | Out-Null
$png = Join-Path $work 'logo.png'
$url = 'file:///' + $svgPath.Replace('\', '/')
$options = '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
    "--user-data-dir=`"$work\edge`"", '--default-background-color=00000000', '--window-size=1024,1024',
    "--screenshot=`"$png`"", "`"$url`""
Start-Process $edge -ArgumentList $options -Wait
if (-not (Test-Path $png)) { throw "Edge hat kein Bild geschrieben" }

# ICO mit PNG-Eintraegen in allen ueblichen Groessen.
Add-Type -AssemblyName System.Drawing
$source = New-Object System.Drawing.Bitmap($png)
$sizes = 16, 20, 24, 32, 40, 48, 64, 128, 256
$images = foreach ($size in $sizes) {
    $small = New-Object System.Drawing.Bitmap($size, $size, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    $g = [System.Drawing.Graphics]::FromImage($small)
    $g.InterpolationMode = 'HighQualityBicubic'
    $g.PixelOffsetMode = 'HighQuality'
    $g.DrawImage($source, 0, 0, $size, $size)
    $stream = New-Object System.IO.MemoryStream
    $small.Save($stream, [System.Drawing.Imaging.ImageFormat]::Png)
    if ($size -eq 256) { $small.Save((Join-Path $root 'art\logo.png'), [System.Drawing.Imaging.ImageFormat]::Png) }
    $g.Dispose(); $small.Dispose()
    , $stream.ToArray()
}
$source.Dispose()

$file = New-Object System.IO.MemoryStream
$writer = New-Object System.IO.BinaryWriter($file)
$writer.Write([uint16]0); $writer.Write([uint16]1); $writer.Write([uint16]$sizes.Count)
$offset = 6 + 16 * $sizes.Count
for ($i = 0; $i -lt $sizes.Count; $i++) {
    $edgeLength = [byte]($sizes[$i] % 256)
    $writer.Write($edgeLength); $writer.Write($edgeLength); $writer.Write([byte]0); $writer.Write([byte]0)
    $writer.Write([uint16]1); $writer.Write([uint16]32)
    $writer.Write([uint32]$images[$i].Length); $writer.Write([uint32]$offset)
    $offset += $images[$i].Length
}
foreach ($image in $images) { $writer.Write([byte[]]$image) }
$writer.Flush()
[IO.File]::WriteAllBytes((Join-Path $root 'art\app.ico'), $file.ToArray())
"Fertig: art\app.ico ($($file.Length) Bytes)"
