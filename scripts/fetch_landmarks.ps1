$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$photoDirectory = Join-Path $projectRoot 'assets\photos'
$targets = @(Get-Content -LiteralPath (Join-Path $photoDirectory 'additions.json') -Raw -Encoding utf8 | ConvertFrom-Json)
$manifestPath = Join-Path $photoDirectory 'manifest.json'
$manifest = @(Get-Content -LiteralPath $manifestPath -Raw -Encoding utf8 | ConvertFrom-Json)
$titles = ($targets | ForEach-Object { $_.title }) -join '|'
$uri = 'https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url%7Cmime%7Cextmetadata&iiurlwidth=900&iiextmetadatafilter=Artist%7CLicenseShortName%7CLicenseUrl&titles=' + [uri]::EscapeDataString($titles)
$headers = @{'User-Agent'='UCASPrecipitationAtlas/0.1 (course project)'}
$response = Invoke-RestMethod -Uri $uri -Headers $headers
$pages = @($response.query.pages.PSObject.Properties.Value)
foreach ($target in $targets) {
    $page = $pages | Where-Object title -eq $target.title | Select-Object -First 1
    $info = $page.imageinfo[0]
    if (!$info.thumburl -or $info.mime -ne 'image/jpeg' -or $info.extmetadata.LicenseShortName.value -notmatch 'CC|Public domain') {
        Write-Output "SKIP $($target.code): missing JPEG or reusable license"
        continue
    }
    $destination = Join-Path $photoDirectory ($target.code + '.jpg')
    Invoke-WebRequest -Uri $info.thumburl -OutFile $destination -Headers $headers
    $record = [pscustomobject]@{
        code=$target.code; city=$target.city; landmark=$target.landmark
        file='./assets/photos/'+$target.code+'.jpg'; title=$page.title
        source=$info.descriptionurl
        artist=([regex]::Replace([string]$info.extmetadata.Artist.value,'<[^>]+>','')).Trim()
        license=$info.extmetadata.LicenseShortName.value
        license_url=$info.extmetadata.LicenseUrl.value
        bytes=(Get-Item -LiteralPath $destination).Length
    }
    $manifest = @($manifest | Where-Object code -ne $target.code) + @($record)
    $manifest | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $manifestPath -Encoding utf8
    Write-Output "OK $($target.code): $($record.license)"
}
