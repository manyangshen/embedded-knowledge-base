#ifndef GATEWAY_H
#define GATEWAY_H
#include <stddef.h>
#include <stdint.h>
size_t mqtt_publish_encode(const char *topic, const uint8_t *payload, size_t n, uint8_t *out, size_t cap);
int mqtt_publish_decode(const uint8_t *buf, size_t n, const uint8_t **topic, size_t *topic_len, const uint8_t **payload, size_t *payload_len);
typedef enum { OTA_IDLE, OTA_DOWNLOADING, OTA_TRIAL } OtaState;
typedef struct { int active, confirmed, candidate, valid[2]; OtaState state; } Ota;
void ota_init(Ota *o);
int ota_begin(Ota *o);
int ota_finish(Ota *o, int verified);
void ota_reboot(Ota *o);
int ota_confirm(Ota *o);
#endif
