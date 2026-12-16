param([string]$folder,[string]$sizes)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$letters=[IO.File]::ReadAllText((Join-Path $folder 'chars'))
foreach($size in $sizes.Split(',')){
 $h=[int]$size
 $cell=$h+2
 $bmp=[Drawing.Bitmap]::new($cell*32,$cell*[Math]::Ceiling($letters.Length/32))
 $gfx=[Drawing.Graphics]::FromImage($bmp)
 $gfx.TextRenderingHint='AntiAliasGridFit'
 $font=[Drawing.Font]::new('Noto Sans JP',[float]($h*0.94),[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
 if($font.Name -ne 'Noto Sans JP'){throw 'Noto Sans JP missing'}
 $fmt=[Drawing.StringFormat]::GenericTypographic.Clone()
 $fmt.FormatFlags="NoWrap,NoClip"
 $fmt.Alignment='Center'
 $fmt.LineAlignment='Center'
 for($i=0;$i -lt $letters.Length;$i++){
  $r=[Drawing.RectangleF]::new(($i%32)*$cell,[Math]::Floor($i/32)*$cell,$cell,$cell)
  $gfx.DrawString([string]$letters[$i],$font,[Drawing.Brushes]::White,$r,$fmt)
 }
 $d=$bmp.LockBits([Drawing.Rectangle]::new(0,0,$bmp.Width,$bmp.Height),'ReadOnly','Format32bppArgb')
 $raw=[byte[]]::new($d.Stride*$bmp.Height)
 [Runtime.InteropServices.Marshal]::Copy($d.Scan0,$raw,0,$raw.Length)
 [IO.File]::WriteAllBytes((Join-Path $folder $size),$raw)
 $bmp.UnlockBits($d)
 $gfx.Dispose()
 $bmp.Dispose()
 $font.Dispose()
 $fmt.Dispose()
}

