# Operate only on the new private Chrome process and this exact loopback origin.
param([Parameter(Mandatory)][ValidatePattern('^mm-check-[a-zA-Z0-9]{6}$')][string]$Session)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$caPath=Join-Path $HOME '.migramind-operator\host\client-ca.pem'
$issuer=[System.Security.Cryptography.X509Certificates.X509Certificate2]::new($caPath)
if ($issuer.Subject -notmatch '^CN=MigraMind isolated client CA( [a-f0-9]{8})?$') {throw 'Invalid staging issuer'}
$label='fictional operator'+$Matches[1]
$now=Get-Date
$found=@(Get-ChildItem Cert:\CurrentUser\My | Where-Object {
    $_.Subject -eq "CN=$label" -and $_.Issuer -eq $issuer.Subject -and $_.HasPrivateKey -and
    $_.NotBefore -lt $now -and $_.NotAfter -gt $now
})
if ($found.Count -ne 1) {throw 'Expected one current staging identity'}
$client=$found[0]
# Verify this public leaf against just this CA without importing any trust.
$pem="-----BEGIN CERTIFICATE-----"+[Environment]::NewLine+
    [Convert]::ToBase64String($client.RawData,[Base64FormattingOptions]::InsertLineBreaks)+
    [Environment]::NewLine+"-----END CERTIFICATE-----"
$pem | openssl.exe verify -trusted $caPath -purpose sslclient | Out-Null
if ($LASTEXITCODE -ne 0) {throw 'Issuer check failed'}

$profile=Join-Path ([IO.Path]::GetTempPath()) $Session
$processes=@(Get-CimInstance Win32_Process -Filter "name='chrome.exe'" | Where-Object {
    $_.CommandLine.Contains("--user-data-dir=$profile") -and $_.CommandLine -notlike '*--type=*'
})
if ($processes.Count -ne 1) {throw 'Expected isolated Chrome process'}
$condition=[System.Windows.Automation.PropertyCondition]::new(
    [System.Windows.Automation.AutomationElement]::ProcessIdProperty,[int]$processes[0].ProcessId)
$children=[System.Windows.Automation.TreeScope]::Children
$desc=[System.Windows.Automation.TreeScope]::Descendants
$any=[System.Windows.Automation.Condition]::TrueCondition
$deadline=[DateTime]::UtcNow.AddSeconds(10)
do {
    $windows=[System.Windows.Automation.AutomationElement]::RootElement.FindAll($children,$condition)
    foreach($window in $windows){
        $dialogs=$window.FindAll($desc,$any) | Where-Object {
            $_.Current.Name -eq 'Select a certificate' -and $_.Current.ControlType.ProgrammaticName -eq 'ControlType.Window'
        }
        foreach($dialog in $dialogs){
            $items=$dialog.FindAll($desc,$any)
            if(!($items | Where-Object {$_.Current.Name -match ' to stage\.localhost:443$'})){continue}
            $grid=$items | Where-Object {$_.Current.ControlType.ProgrammaticName -eq 'ControlType.DataGrid'} | Select-Object -First 1
            $table=$grid.GetCurrentPattern([System.Windows.Automation.GridPattern]::Pattern)
            for($i=0;$i -lt $table.Current.RowCount;$i++){
                $cell=$table.GetItem($i,0)
                if($cell.Current.Name -ne $label){continue}
                $serial=$table.GetItem($i,2).Current.Name -replace '[^a-fA-F0-9]',''
                if($serial -ne $client.SerialNumber){continue}
                $cell.GetCurrentPattern([System.Windows.Automation.ScrollItemPattern]::Pattern).ScrollIntoView()
                Start-Sleep -Milliseconds 100
                $row=[System.Windows.Automation.TreeWalker]::RawViewWalker.GetParent($table.GetItem($i,0))
                $row.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
                Start-Sleep -Milliseconds 150
                if (!$row.GetCurrentPropertyValue([System.Windows.Automation.SelectionItemPattern]::IsSelectedProperty) -or
                    $table.GetItem($i,0).Current.Name -ne $label -or
                    ($table.GetItem($i,2).Current.Name -replace '[^a-fA-F0-9]','') -ne $serial){
                    throw 'Client selection not confirmed'
                }
                $ok=$items | Where-Object {$_.Current.Name -eq 'OK' -and $_.Current.ControlType.ProgrammaticName -eq 'ControlType.Button'}
                $ok.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
                Write-Output 'Verified staging selection'
                exit 0
            }
            throw 'No matching certificate row'
        }
    }
    Start-Sleep -Milliseconds 250
} while ([DateTime]::UtcNow -lt $deadline)
throw 'No verified staging dialog'
