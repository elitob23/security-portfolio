// Name:        FortiGate admin login success from an external IP
// Purpose:     Alerts when any administrator successfully logs in to a FortiGate
//              from a non-private (internet) source IP
// Data source: Fortinet FortiGate system event logs (#repo=fortinet),
//              logid 0100032001 "Admin login successful"
// ATT&CK:      TA0001 Initial Access, T1078 Valid Accounts, T1110 Brute Force,
//              T1190 Exploit Public-Facing Application
// Severity:    High
// FP notes:    Internal admin logins (RFC 1918 ranges) are excluded. Loopback (127.0.0.0/8)
//              is deliberately NOT excluded, because FortiOS authentication-bypass exploits
//              have logged fake admin logins from spoofed addresses like 127.0.0.1.
//              If a vendor ever needs external admin access, drop their IPs with an
//              explicit filter. Don't widen the private ranges
// Schedule:    Correlation rule, every 15 minutes, lookback 15 minutes, ingest time
// Status:      Production

#repo=fortinet Vendor.subtype=system Vendor.logid="0100032001"
| !cidr(source.ip, subnet=["10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"])
| groupBy([observer.name, user.name, source.ip, Vendor.ui],
    function=[count(), min(@timestamp, as=first_seen), max(@timestamp, as=last_seen), collect([Vendor.msg], limit=3)])
