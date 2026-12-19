#include "../../../hardware/firmware/esp32_devkit_hub/speed_pi.h"
float f(void){SpeedPi c; speed_pi_init(&c,1.0f,2.0f,0.02f,0.0f,0.78f); return speed_pi_step(&c,0.3f,0.1f);}
