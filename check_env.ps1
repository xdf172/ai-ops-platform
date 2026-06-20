Write-Host "===== 虚拟化状态 =====" -ForegroundColor Cyan

$cpu = Get-WmiObject Win32_Processor
$cs = Get-WmiObject Win32_ComputerSystem

Write-Host "BIOS 虚拟化开启: $($cpu.VirtualizationFirmwareEnabled)"
Write-Host "Hypervisor 运行中: $($cs.HypervisorPresent)"
Write-Host "SLAT (二级地址转换): $($cpu.SecondLevelAddressTranslationExtensions)"

Write-Host "`n===== Windows 虚拟化相关功能 =====" -ForegroundColor Cyan
$features = @(
    'Microsoft-Windows-Subsystem-Linux',
    'VirtualMachinePlatform',
    'Microsoft-Hyper-V-All',
    'Microsoft-Hyper-V',
    'HypervisorPlatform'
)

foreach ($f in $features) {
    try {
        $state = (Get-WindowsOptionalFeature -Online -FeatureName $f -ErrorAction Stop).State
        Write-Host "$f => $state"
    } catch {
        Write-Host "$f => 不可用 (家庭版不支持)"
    }
}

Write-Host "`n===== VMware 服务状态 =====" -ForegroundColor Cyan
Get-Service | Where-Object { $_.Name -match 'vmware|vmnat|vmnet' } | Format-Table Name, Status

Write-Host "===== WSL 内核状态 =====" -ForegroundColor Cyan
try {
    wsl --status
} catch {
    Write-Host "wsl --status 失败"
}

Write-Host "`n===== 核心隔离/内存完整性 =====" -ForegroundColor Cyan
try {
    $vbs = Get-ItemProperty -Path "HKLM:\System\CurrentControlSet\Control\DeviceGuard" -ErrorAction Stop
    Write-Host "VirtualizationBasedSecurity: $($vbs.EnableVirtualizationBasedSecurity)"
    Write-Host "HypervisorEnforcedCodeIntegrity: $($vbs.HypervisorEnforcedCodeIntegrity)"
} catch {
    Write-Host "未找到 VBS 注册表项"
}
