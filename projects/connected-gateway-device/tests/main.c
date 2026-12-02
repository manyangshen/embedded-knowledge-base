#include "gateway.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    uint8_t b[256], data[130]; memset(data, 0x55, sizeof data);
    const uint8_t *t, *p; size_t tl, pl;
    size_t n = mqtt_publish_encode("a/b", data, sizeof data, b, sizeof b);
    assert(n && (b[1] & 128));
    assert(mqtt_publish_decode(b, n, &t, &tl, &p, &pl));
    assert(tl == 3 && !memcmp(t, "a/b", 3) && pl == sizeof data && !memcmp(p, data, pl));
    assert(!mqtt_publish_decode(b, n - 1, &t, &tl, &p, &pl));
    assert(!mqtt_publish_encode("a/+", data, 1, b, sizeof b));
    assert(!mqtt_publish_encode("a", data, 1, b, 2));
    n = mqtt_publish_encode("a", NULL, 0, b, sizeof b);
    assert(n == 5 && mqtt_publish_decode(b, n, &t, &tl, &p, &pl) && pl == 0);
    const uint8_t overlong[] = {0x30, 0x83, 0x00, 0x00, 0x01, 'a'};
    assert(!mqtt_publish_decode(overlong, sizeof overlong, &t, &tl, &p, &pl));
    Ota o; ota_init(&o); assert(!ota_confirm(&o));
    assert(ota_begin(&o) && !ota_begin(&o)); ota_reboot(&o);
    assert(o.active == 0 && o.confirmed == 0 && o.state == OTA_IDLE);
    assert(ota_begin(&o) && !ota_finish(&o, 0)); assert(o.active == 0);
    assert(ota_begin(&o) && ota_finish(&o, 1)); assert(o.active == 1 && o.confirmed == 0);
    ota_reboot(&o); assert(o.active == 0 && !o.valid[1]);
    assert(ota_begin(&o) && ota_finish(&o, 1) && ota_confirm(&o));
    ota_reboot(&o); assert(o.active == 1 && o.confirmed == 1);
    assert(ota_begin(&o) && o.candidate == 0 && ota_finish(&o, 1));
    ota_reboot(&o); assert(o.active == 1 && o.confirmed == 1);
    puts("网关测试通过：MQTT 编解码与异常帧、OTA 失败/掉电回滚和确认");
    return 0;
}
