#ifndef __SAM3_USB_CDC_EP_H
#define __SAM3_USB_CDC_EP_H

enum {
    USB_CDC_EP_ACM = 3,
    USB_CDC_EP_BULK_OUT = 1,
    USB_CDC_EP_BULK_IN = 2,
};

// Keep the board-specific endpoint IDs and the shared CDC packet sizes.
enum {
    USB_CDC_EP0_SIZE = 16,
    USB_CDC_EP_ACM_SIZE = 8,
    USB_CDC_EP_BULK_OUT_SIZE = 64,
    USB_CDC_EP_BULK_IN_SIZE = 64,
};

#endif // usb_cdc_ep.h
