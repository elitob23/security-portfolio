// Name:        FortiGate: which WAN interface exposes admin ports?
// Purpose:     For each WAN IP, shows whether connections to common admin and
//              management ports were allowed or denied (local-in traffic)
// Data source: Fortinet FortiGate traffic logs (#repo=fortinet), subtype=local
// ATT&CK:      T1190 Exploit Public-Facing Application, T1133 External Remote Services
// Reading:     action=deny -> closed
//              action=close / server-rst / client-rst / timeout -> the connection was
//              ACCEPTED, so something is listening on that IP and port
// Replace:     REPLACE_WITH_FIREWALL_NAME, REPLACE_WITH_WAN1_IP, REPLACE_WITH_WAN2_IP
// Time range:  Last 8 hours
// Status:      Tested

#repo=fortinet Vendor.devname="REPLACE_WITH_FIREWALL_NAME" Vendor.type=traffic Vendor.subtype=local
  destination.port=/^(22|443|4434|4443|10443|8443)$/
| in(field=destination.ip, values=["REPLACE_WITH_WAN1_IP", "REPLACE_WITH_WAN2_IP"])
| groupBy([destination.ip, destination.port, Vendor.srcintf, Vendor.action], function=count())
| sort([destination.ip, destination.port])
