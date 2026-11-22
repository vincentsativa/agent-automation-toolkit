# Take ownership + grant FullControl on the protected UserChoice keys so the
# hash-write script can set Chrome as default. Run elevated.
$ErrorActionPreference = 'Stop'
$subs = @('http', 'https')
foreach ($proto in $subs) {
    $keyPath = "HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\$proto\UserChoice"
    Write-Host "Processing $proto"
    # Try to open and take ownership via .NET
    $reg = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey(
        "Software\Microsoft\Windows\Shell\Associations\UrlAssociations\$proto\UserChoice",
        [Microsoft.Win32.RegistryKeyPermissionCheck]::ReadWriteSubTree,
        [System.Security.AccessControl.RegistryRights]::TakeOwnership)
    if ($reg) {
        $acl = $reg.GetAccessControl([System.Security.AccessControl.AccessControlSections]::All)
        $currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
        $rule = New-Object System.Security.AccessControl.RegistryAccessRule(
            $currentUser, "FullControl", "ContainerInherit", "None", "Allow")
        $acl.SetOwner($currentUser)
        $acl.AddAccessRule($rule)
        $reg.SetAccessControl($acl)
        $reg.Close()
        Write-Host "  ownership taken for $proto"
    } else {
        Write-Host "  could not open $proto (may already be writable)"
    }
}
Write-Host "ACL update DONE"
