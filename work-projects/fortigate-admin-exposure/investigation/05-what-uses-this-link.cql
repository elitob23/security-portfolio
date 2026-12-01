// Name:        FortiGate: what actually uses this WAN link?
// Purpose:     Before changing a WAN interface, lists the allowed traffic that
//              flows through it, so you know what a change could break
// Data source: Fortinet FortiGate traffic logs (#repo=fortinet), subtype=forward
// Reading:     Every row is a flow that depends on this link. Re-run after the
//              change and confirm the same flows are still there
// FP notes:    Sums of sentbyte / rcvdbyte can be wildly wrong on long-lived
//              sessions. Use session counts, not bytes
// Replace:     REPLACE_WITH_FIREWALL_NAME, REPLACE_WITH_WAN_INTERFACE (the FortiGate interface name)
// Time range:  Last 24 hours
// Status:      Tested

#repo=fortinet Vendor.devname="REPLACE_WITH_FIREWALL_NAME" Vendor.type=traffic Vendor.subtype=forward
  (Vendor.dstintf="REPLACE_WITH_WAN_INTERFACE" OR Vendor.srcintf="REPLACE_WITH_WAN_INTERFACE") Vendor.action!="deny"
| groupBy([Vendor.srcintf, source.ip, Vendor.dstintf, destination.ip, destination.port, Vendor.policyname], function=count())
| sort(_count, order=desc, limit=15)
