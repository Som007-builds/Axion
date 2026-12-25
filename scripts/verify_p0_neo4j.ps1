# Run from the repo root. Requires the local image and an already-running Docker engine.
$ErrorActionPreference = 'Stop'
$previousAuth = $env:NEO4J_AUTH
$previousPassword = $env:AXION_P0_PASSWORD
$previousAddress = $env:AXION_P0_EPHEMERAL
$container = $null
try {
    $env:AXION_P0_PASSWORD = [guid]::NewGuid().ToString('N')
    $env:NEO4J_AUTH = 'neo4j/' + $env:AXION_P0_PASSWORD
    $id = docker run --pull=never --rm -d -p 127.0.0.1::7687 -e NEO4J_AUTH `
        -e NEO4J_server_memory_heap_max__size=512m `
        -e NEO4J_server_memory_pagecache_size=128m neo4j:5.18-community
    if ($LASTEXITCODE -ne 0 -or $id -notmatch '^[a-f0-9]{64}$') {
        throw 'Disposable container start failed'
    }
    $container = $id
    $env:AXION_P0_EPHEMERAL = docker port $container 7687/tcp
    if ($LASTEXITCODE -ne 0 -or $env:AXION_P0_EPHEMERAL -notmatch '^127\.0\.0\.1:\d+$') {
        throw 'Expected a loopback-only port'
    }
    .\venv\Scripts\python.exe -B -m scripts.verify_p0_neo4j
    if ($LASTEXITCODE -ne 0) { throw 'P0 integration checks failed' }
} finally {
    $env:NEO4J_AUTH = $previousAuth
    $env:AXION_P0_PASSWORD = $previousPassword
    $env:AXION_P0_EPHEMERAL = $previousAddress
    if ($container) {
        docker rm -f $container | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Check disposable container cleanup' }
    }
}
