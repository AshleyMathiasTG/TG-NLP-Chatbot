# Test bank of questions against the live chat API and grade them.
$tests = @(
    # ----- Financial: contracts & projects -----
    @{cat='Financial';        text='Show total contract value by project status'},
    @{cat='Financial';        text='Top 10 projects by estimated value with client and region'},
    @{cat='Financial';        text='Top 10 clients by lifetime contract value with project count'},
    @{cat='Financial';        text='What is the total contract value of active projects in California?'},
    @{cat='Financial';        text='List active projects with their contract value and project manager'},
    @{cat='Financial';        text='Show total estimated value by region'},

    # ----- Financial: invoices & cash -----
    @{cat='Cash';             text='Total invoice amount by month for 2023'},
    @{cat='Cash';             text='Cash flow by month for 2023: invoiced vs paid amounts. Show a bar chart.'},
    @{cat='Cash';             text='Aging: total invoice amount by status across the portfolio'},
    @{cat='Cash';             text='Top 10 vendors by total invoice amount'},
    @{cat='Cash';             text='Total amount paid by payment method'},

    # ----- Financial: change orders -----
    @{cat='Change Orders';    text='Top 10 change orders by amount with project and status'},
    @{cat='Change Orders';    text='Total change order amount by co_type'},
    @{cat='Change Orders';    text='Count of approved change orders by project'},

    # ----- Workforce -----
    @{cat='Workforce';        text='How many employees do we have by department?'},
    @{cat='Workforce';        text='Number of active employees by craft type'},
    @{cat='Workforce';        text='Employees with certifications expiring in the next 90 days'},
    @{cat='Workforce';        text='Show employee count by region'},

    # ----- Safety -----
    @{cat='Safety';           text='OSHA-recordable safety incidents by project for the last 12 months'},
    @{cat='Safety';           text='Count of safety incidents by severity'},
    @{cat='Safety';           text='Total days lost due to safety incidents by project'},

    # ----- Operations / Quality -----
    @{cat='Operations';       text='Open punchlist items by priority across active projects'},
    @{cat='Operations';       text='List open RFIs with schedule impact days'},
    @{cat='Operations';       text='Submittals pending review older than 14 days'},
    @{cat='Operations';       text='Inspection records with result Fail in the last 6 months'},

    # ----- Equipment & materials -----
    @{cat='Equipment';        text='Count of equipment by status and region'},
    @{cat='Equipment';        text='Show equipment currently assigned to projects'},
    @{cat='Materials';        text='Material requisitions still pending'},
    @{cat='Materials';        text='Top 10 purchase orders by amount with vendor and project'},

    # ----- Subcontracts & vendors -----
    @{cat='Subcontracts';     text='Show active subcontracts with contract value by trade'},
    @{cat='Vendors';          text='Top 10 vendors by purchase order amount'},

    # ----- Charts (explicit chart asks) -----
    @{cat='Chart-Bar';        text='Show me a bar chart of total contract value by project status'; chart=$true},
    @{cat='Chart-Pie';        text='Show me a pie chart of count of projects by status'; chart=$true},
    @{cat='Chart-Doughnut';   text='Show me a doughnut chart of equipment by status'; chart=$true},
    @{cat='Chart-Line';       text='Show a line chart of total invoice amount by month for 2023'; chart=$true},
    @{cat='Chart-Bar-Multi';  text='Cash flow by month for 2023: invoiced vs. paid amounts. Show a bar chart.'; chart=$true; series=2},
    @{cat='Chart-HBar';       text='Show a horizontal bar chart of top 10 active projects by estimated value'; chart=$true},
    @{cat='Chart-Bar';        text='Bar chart of OSHA-recordable safety incidents by project for the last 12 months'; chart=$true},
    @{cat='Chart-Bar';        text='Show a bar chart of total purchase order amount by region'; chart=$true},
    @{cat='Chart-Pie';        text='Pie chart of subcontract value by trade'; chart=$true},
    @{cat='Chart-Bar';        text='Bar chart of open punchlist items by priority'; chart=$true}
)

$results = @()
$i = 0
foreach ($t in $tests) {
    $i++
    $sessionId = "qbank-test-$i"
    $body = @{ text = $t.text; session_id = $sessionId } | ConvertTo-Json -Compress
    $status = 'FAIL'
    $rows = 0
    $hasChart = $false
    $datasetCount = 0
    $err = $null
    $reply = ''
    try {
        $r = Invoke-RestMethod -Uri http://localhost:8002/api/chat -Method Post -Body $body -ContentType "application/json" -TimeoutSec 120
        $reply = if ($r.reply) { $r.reply.Substring(0, [Math]::Min(80, $r.reply.Length)) } else { '' }
        $rows = if ($r.results) { ($r.results | Measure-Object).Count } else { 0 }
        $hasChart = [bool]$r.chart_data
        $datasetCount = if ($r.chart_data) { ($r.chart_data.datasets | Measure-Object).Count } else { 0 }
        $err = $r.error
        $needsChart = $t.ContainsKey('chart') -and $t.chart
        $needsSeries = if ($t.ContainsKey('series')) { $t.series } else { 1 }
        if ($err) { $status = "FAIL: $err" }
        elseif ($rows -lt 1 -and -not $needsChart) { $status = 'FAIL: 0 rows' }
        elseif ($needsChart -and -not $hasChart) { $status = 'FAIL: no chart' }
        elseif ($needsChart -and $datasetCount -lt $needsSeries) { $status = "FAIL: chart datasets=$datasetCount expected>=$needsSeries" }
        else { $status = 'PASS' }
    } catch {
        $status = "FAIL: HTTP $_"
    }
    Write-Host ("[{0,2}] {1,-16} {2}  rows={3} chart={4}/{5}  {6}" -f $i, $t.cat, $status, $rows, $hasChart, $datasetCount, $t.text)
    $results += [pscustomobject]@{
        idx        = $i
        category   = $t.cat
        question   = $t.text
        status     = $status
        rows       = $rows
        hasChart   = $hasChart
        datasets   = $datasetCount
        error      = $err
        replyPreview = $reply
    }
}

Write-Host ""
Write-Host "===== SUMMARY ====="
$pass = ($results | Where-Object { $_.status -eq 'PASS' } | Measure-Object).Count
$total = ($results | Measure-Object).Count
Write-Host ("PASS: $pass / $total")
Write-Host ""
Write-Host "Failures:"
$results | Where-Object { $_.status -ne 'PASS' } | ForEach-Object {
    Write-Host ("  [{0}] {1}: {2}" -f $_.idx, $_.status, $_.question)
}
$results | Export-Csv -NoTypeInformation -Path "C:\Users\AshleyMathias\Documents\TG NLP Chabot\nl-sql-chatbot\question_test_results.csv"
Write-Host ""
Write-Host "Saved: nl-sql-chatbot\question_test_results.csv"
