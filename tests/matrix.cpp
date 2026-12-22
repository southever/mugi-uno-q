#include "../pet/sketch/Mugi.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>

int main(int argc, char **argv) {
  Mugi p;
  uint8_t msg[]={1,0,0,2,1,6,55,1};
  if (argc==3) {
    msg[1]=uint8_t(atoi(argv[1]));
    assert(p.accept(msg,8,0));
    p.tick(uint32_t(atoi(argv[2])));
    for (int i=0;i<104;i++) printf("%d", p.pixels[i]);
    return 0;
  }
  for (uint8_t pose=0;pose<=Mugi::YARN;pose++) {
    msg[1]=pose;
    int varied=0;
    for (int br=1;br<8;br++) {
      msg[5]=br;
      for (int look=0;look<15;look++) {
        msg[2]++; msg[3]=look%5; msg[4]=look/5;
        uint8_t last[104]={};
        for (uint32_t t=0;t<15200;t+=37) {
          assert(p.accept(msg,8,t));
          p.tick(t);
          int total=0;
          for (auto x:p.pixels) {
            assert(x<=br);
            total+=x;
          }
          assert(total>0);
          if (t && memcmp(p.pixels,last,104)) varied++;
          memcpy(last,p.pixels,104);
          assert(p.left<=6 && p.right<=6);
        }
      }
    }
    assert(varied>0);
  }
  assert(!p.accept(msg,7,0));
  msg[1]=16;
  assert(!p.accept(msg,8,0));
  msg[1]=Mugi::LOVE; msg[7]=0;
  assert(p.accept(msg,8,0xfffffff0));
  p.tick(338);
  assert(p.pose==Mugi::LOVE && p.left==0 && p.right==0);
  p.tick(3900);
  assert(p.pose==Mugi::IDLE);
  puts("16 poses x 7 intensities x 15 gazes x 411 ticks | packets, wrap, watchdog OK");
}
