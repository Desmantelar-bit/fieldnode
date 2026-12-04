# BLE GATT mule transport

The implementation uses the Nordic UART Service UUIDs already selected by the
S14-T6 decision. The node sends versioned JSON frames through `TX_UUID` and
receives hello/ACK frames through `RX_UUID`.

The application must provide the custody protocol around this transport:

1. persist an origin record in flash before advertising it;
2. fragment frames according to the negotiated effective MTU;
3. include `session_id`, `message_id`, fragment number/total and `payload_hash`;
4. notify only after the mobile mule has persisted the complete message;
5. keep the origin copy until the final gateway ACK returns.

This library does not claim background execution, radio range, Android
compatibility or physical validation. Those require the S14-T6 bench run.
