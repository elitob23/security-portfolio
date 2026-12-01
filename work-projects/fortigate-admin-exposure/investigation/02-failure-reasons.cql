// Name:        FortiGate admin brute force: why did the logins fail?
// Purpose:     Breaks failed admin logins down by failure reason. This shows which
//              usernames actually exist on the firewall
// Data source: Fortinet FortiGate system event logs (#repo=fortinet)
// ATT&CK:      T1110 Brute Force
// Reading:     reason=name_invalid  -> the username doesn't exist
//              reason=passwd_invalid or ip_blocked on a name -> the account EXISTS
//              and is being targeted. Rename, disable or restrict it
// Time range:  Last 7 days
// Status:      Tested

#repo=fortinet Vendor.logdesc="Admin login failed"
| groupBy([Vendor.reason], function=[count(), count(user.name, distinct=true, as=users), count(source.ip, distinct=true, as=ips)])
