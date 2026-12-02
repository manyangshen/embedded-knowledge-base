#include "gateway.h"
#include <string.h>
/* MQTT 3.1.1 QoS 0 PUBLISH，仅处理单报文，最大剩余长度 16383。 */
size_t mqtt_publish_encode(const char *topic, const uint8_t *payload, size_t n, uint8_t *out, size_t cap) {
    if (!topic || !out || (!payload && n)) return 0;
    size_t t = strlen(topic);
    if (!t || t > 16381 || n > 16381 - t || strchr(topic, '+') || strchr(topic, '#')) return 0;
    size_t rem = 2 + t + n, header = rem < 128 ? 2 : 3;
    if (cap < header + rem) return 0;
    out[0] = 0x30; out[1] = (uint8_t)(rem % 128);
    if (header == 3) { out[1] |= 0x80; out[2] = (uint8_t)(rem / 128); }
    out[header] = (uint8_t)(t >> 8); out[header+1] = (uint8_t)t;
    memcpy(out + header + 2, topic, t);
    if (n) memcpy(out + header + 2 + t, payload, n);
    return header + rem;
}
int mqtt_publish_decode(const uint8_t *buf, size_t n, const uint8_t **topic, size_t *topic_len, const uint8_t **payload, size_t *payload_len) {
    if (!buf || !topic || !topic_len || !payload || !payload_len || n < 4 || buf[0] != 0x30) return 0;
    size_t h = 2, rem = buf[1] & 127;
    if (buf[1] & 128) {
        if (n < 5 || (buf[2] & 128) || !buf[2]) return 0;
        rem += (size_t)buf[2] * 128; h = 3;
    }
    if (rem != n - h || rem < 3) return 0;
    size_t t = ((size_t)buf[h] << 8) | buf[h+1];
    if (!t || t > rem - 2) return 0;
    for (size_t i = 0; i < t; ++i) if (!buf[h+2+i] || buf[h+2+i] == '+' || buf[h+2+i] == '#') return 0;
    *topic = buf + h + 2; *topic_len = t;
    *payload = *topic + t; *payload_len = rem - 2 - t;
    return 1;
}
void ota_init(Ota *o) { *o = (Ota){.active=0, .confirmed=0, .candidate=1, .valid={1,0}, .state=OTA_IDLE}; }
int ota_begin(Ota *o) {
    if (o->state != OTA_IDLE) return 0;
    o->candidate = 1 - o->confirmed; o->valid[o->candidate] = 0; o->state = OTA_DOWNLOADING; return 1;
}
int ota_finish(Ota *o, int verified) {
    if (o->state != OTA_DOWNLOADING) return 0;
    if (!verified) { o->state = OTA_IDLE; return 0; }
    o->valid[o->candidate] = 1; o->active = o->candidate; o->state = OTA_TRIAL; return 1;
}
void ota_reboot(Ota *o) {
    /* 下载中断及试运行未确认均回退到已确认分区。 */
    if (o->state != OTA_IDLE) { o->active = o->confirmed; o->valid[o->candidate] = 0; o->state = OTA_IDLE; }
}
int ota_confirm(Ota *o) {
    if (o->state != OTA_TRIAL || o->active != o->candidate || !o->valid[o->candidate]) return 0;
    o->confirmed = o->active; o->state = OTA_IDLE; return 1;
}
