// GP36 bench test 04 - ESP32-CAM (AI Thinker, OV2640) video stream to the laptop over Wi-Fi. 2026-12-17
// Board in Arduino IDE: "AI Thinker ESP32-CAM". Power and upload: USB through the ESP32-CAM-MB board.
// Wi-Fi name and password: file secrets.h (second tab). 2.4 GHz network only.
// If the Wi-Fi does not connect in 20 s the camera opens its own network "GP36-CAM" (password gp36test).
// After start the Serial Monitor (115200) prints the links:
//   http://<ip>/            page with the live picture
//   http://<ip>/jpg         one picture
//   http://<ip>:81/stream   MJPEG stream (for detect_stream.py --source)
#include <WiFi.h>
#include "esp_camera.h"
#include "esp_http_server.h"
#include "secrets.h"

// AI Thinker ESP32-CAM pin map
#define PWDN_GPIO   32
#define RESET_GPIO  -1
#define XCLK_GPIO    0
#define SIOD_GPIO   26
#define SIOC_GPIO   27
#define Y9_GPIO     35
#define Y8_GPIO     34
#define Y7_GPIO     39
#define Y6_GPIO     36
#define Y5_GPIO     21
#define Y4_GPIO     19
#define Y3_GPIO     18
#define Y2_GPIO      5
#define VSYNC_GPIO  25
#define HREF_GPIO   23
#define PCLK_GPIO   22
#define FLASH_LED    4     // bright white LED, kept off

const unsigned long WIFI_TIMEOUT_MS = 20000;
volatile unsigned long framesSent = 0, bytesSent = 0;
httpd_handle_t pageServer = NULL, streamServer = NULL;

static const char PAGE[] =
  "<!DOCTYPE html><html><head><meta name='viewport' content='width=device-width'><title>GP36 camera</title></head>"
  "<body style='font-family:sans-serif;text-align:center'><h3>GP36 test04 - ESP32-CAM</h3>"
  "<img id='v' style='max-width:100%'><script>"
  "document.getElementById('v').src='http://'+location.hostname+':81/stream';</script></body></html>";

static esp_err_t pageHandler(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/html");
  return httpd_resp_send(req, PAGE, HTTPD_RESP_USE_STRLEN);
}

static esp_err_t jpgHandler(httpd_req_t *req) {
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) return httpd_resp_send_500(req);
  httpd_resp_set_type(req, "image/jpeg");
  esp_err_t res = httpd_resp_send(req, (const char *)fb->buf, fb->len);
  esp_camera_fb_return(fb);
  return res;
}

static esp_err_t streamHandler(httpd_req_t *req) {
  char head[96];
  esp_err_t res = httpd_resp_set_type(req, "multipart/x-mixed-replace;boundary=gp36frame");
  Serial.println("stream: client connected");
  while (res == ESP_OK) {
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) { Serial.println("stream: no frame from the camera"); res = ESP_FAIL; break; }
    size_t len = fb->len;
    int n = snprintf(head, sizeof(head), "\r\n--gp36frame\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n",
                     (unsigned)len);
    res = httpd_resp_send_chunk(req, head, n);
    if (res == ESP_OK) res = httpd_resp_send_chunk(req, (const char *)fb->buf, len);
    esp_camera_fb_return(fb);
    if (res == ESP_OK) { framesSent = framesSent + 1; bytesSent = bytesSent + len; }
  }
  Serial.println("stream: client left");
  return res;
}

bool startCamera() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = Y2_GPIO;  c.pin_d1 = Y3_GPIO;  c.pin_d2 = Y4_GPIO;  c.pin_d3 = Y5_GPIO;
  c.pin_d4 = Y6_GPIO;  c.pin_d5 = Y7_GPIO;  c.pin_d6 = Y8_GPIO;  c.pin_d7 = Y9_GPIO;
  c.pin_xclk = XCLK_GPIO;
  c.pin_pclk = PCLK_GPIO;
  c.pin_vsync = VSYNC_GPIO;
  c.pin_href = HREF_GPIO;
  c.pin_sccb_sda = SIOD_GPIO;
  c.pin_sccb_scl = SIOC_GPIO;
  c.pin_pwdn = PWDN_GPIO;
  c.pin_reset = RESET_GPIO;
  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;
  bool ps = psramFound();
  c.frame_size = ps ? FRAMESIZE_VGA : FRAMESIZE_QVGA;      // 640x480, or 320x240 without PSRAM
  c.jpeg_quality = 12;                                     // 10 = better picture, 20 = smaller files
  c.fb_count = ps ? 2 : 1;
  c.fb_location = ps ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  c.grab_mode = ps ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;   // newest frame = less delay
  Serial.printf("PSRAM: %s\n", ps ? "yes" : "NO (small picture)");
  esp_err_t err = esp_camera_init(&c);
  if (err != ESP_OK) {
    Serial.printf("CAMERA ERROR 0x%x - check the ribbon cable and its lock\n", err);
    return false;
  }
  Serial.println("camera OK");
  return true;
}

void startServers() {
  httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
  httpd_uri_t page = {};
  page.uri = "/"; page.method = HTTP_GET; page.handler = pageHandler;
  httpd_uri_t jpg = {};
  jpg.uri = "/jpg"; jpg.method = HTTP_GET; jpg.handler = jpgHandler;
  httpd_uri_t stream = {};
  stream.uri = "/stream"; stream.method = HTTP_GET; stream.handler = streamHandler;
  if (httpd_start(&pageServer, &cfg) == ESP_OK) {
    httpd_register_uri_handler(pageServer, &page);
    httpd_register_uri_handler(pageServer, &jpg);
  }
  cfg.server_port = 81;
  cfg.ctrl_port += 1;
  if (httpd_start(&streamServer, &cfg) == ESP_OK) httpd_register_uri_handler(streamServer, &stream);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nGP36 test04: ESP32-CAM stream");
  pinMode(FLASH_LED, OUTPUT);
  digitalWrite(FLASH_LED, LOW);
  if (!startCamera()) while (true) delay(1000);

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Wi-Fi");
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < WIFI_TIMEOUT_MS) { delay(500); Serial.print("."); }
  String ip;
  if (WiFi.status() == WL_CONNECTED) {
    ip = WiFi.localIP().toString();
    Serial.printf("\nconnected, signal %d dBm\n", (int)WiFi.RSSI());
  } else {
    WiFi.disconnect();
    WiFi.mode(WIFI_AP);
    WiFi.softAP("GP36-CAM", "gp36test");
    ip = WiFi.softAPIP().toString();
    Serial.println("\nWi-Fi NOT connected -> join the network GP36-CAM (password gp36test) from the laptop");
  }
  startServers();
  Serial.printf("OPEN:   http://%s/\nSTREAM: http://%s:81/stream\n", ip.c_str(), ip.c_str());
}

void loop() {
  static unsigned long lastF = 0, lastB = 0, t = millis();
  delay(5000);
  unsigned long now = millis(), f = framesSent, b = bytesSent;
  if (f != lastF) {
    float s = (now - t) / 1000.0f;
    Serial.printf("%.1f fps, %.0f kB/s, about %lu kB per frame\n", (f - lastF) / s, (b - lastB) / 1024.0f / s,
                  (b - lastB) / (f - lastF) / 1024);
  }
  lastF = f; lastB = b; t = now;
}
