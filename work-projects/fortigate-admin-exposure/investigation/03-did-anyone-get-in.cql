// Name:        FortiGate admin brute force: did anyone get in?
// Purpose:     Lists every admin login success and logout, with source country,
//              so a brute force can be confirmed as failed (or not)
// Data source: Fortinet FortiGate system event logs (#repo=fortinet)
//              logid 0100032001 = admin login successful
//              logid 0100032003 = admin logout
// ATT&CK:      T1078 Valid Accounts
// FP notes:    Zero results only means something once you've proven that successful
//              logins reach the SIEM. Do a test login first and confirm it shows up
// Time range:  Last 30 days
// Status:      Tested

#repo=fortinet Vendor.subtype=system Vendor.logid=/^010003200[13]$/
| ipLocation(source.ip)
| select([@timestamp, Vendor.logdesc, user.name, source.ip, source.ip.country, destination.ip, Vendor.ui])
| sort(@timestamp, order=desc, limit=50)
