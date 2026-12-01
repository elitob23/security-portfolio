// Name:        FortiGate admin brute force: where is it coming from?
// Purpose:     Sizes a spike in failed admin logins by source country, with the
//              number of distinct source IPs and usernames per country
// Data source: Fortinet FortiGate system event logs (#repo=fortinet)
// ATT&CK:      T1110 Brute Force
// FP notes:    Uses distinct counts instead of grouping by IP + username. That
//              combination can pass 20k groups and silently drop rows
// Time range:  Last 7 days
// Status:      Tested

#repo=fortinet Vendor.logdesc="Admin login failed"
| ipLocation(source.ip)
| groupBy([source.ip.country], function=[count(), count(source.ip, distinct=true, as=ips), count(user.name, distinct=true, as=users)])
| sort(_count, order=desc, limit=15)
