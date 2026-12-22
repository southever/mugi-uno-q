// UNO Q. The matrix and both RGB indicators are on the board.
#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>
#include <vector>
#include "Mugi.h"

Arduino_LED_Matrix matrix;
Mugi pet;
const int rgbPins[6] = {LED3_R, LED3_G, LED3_B, LED4_R, LED4_G, LED4_B};
uint32_t lastFrame;
uint16_t frames;
uint8_t previousLights = 0xff;

void renderPet(uint32_t now) {
  pet.tick(now);
  matrix.draw(pet.pixels);
  uint8_t lights = pet.left | (pet.right << 3);
  if (lights != previousLights) {
    for (int i=0; i<6; ++i)
      digitalWrite(rgbPins[i], (lights & (1u << i)) ? LOW : HIGH);
    previousLights = lights;
  }
  ++frames;
  lastFrame = now;
}

// provide_safe executes alongside loop(), never midway through a draw.
std::vector<uint8_t> syncPet(std::vector<uint8_t> packet) {
  uint32_t now = millis();
  if (!pet.accept(packet.data(), packet.size(), now)) return {};
  renderPet(now);
  std::vector<uint8_t> reply;
  reply.reserve(111);
  reply.insert(reply.end(), {1, pet.pose, pet.seq, pet.left, pet.right,
                            uint8_t(frames & 255), uint8_t(frames >> 8)});
  reply.insert(reply.end(), pet.pixels, pet.pixels + 104);
  return reply;
}

void setup() {
  for (int pin : rgbPins) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, HIGH);
  }
  matrix.begin();
  matrix.setGrayscaleBits(3);
  renderPet(millis());
  Bridge.begin();
  Bridge.provide_safe("mugi.sync", syncPet);
}

void loop() {
  uint32_t now = millis();
  if (now - lastFrame >= 40) renderPet(now);
  delay(2);
}
