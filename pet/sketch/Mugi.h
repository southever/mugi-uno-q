#pragma once
#include <stdint.h>
#include <stddef.h>
#include <initializer_list>
#include <string.h>

// No Arduino dependencies here. The very same renderer runs in the host tests.
struct Mugi {
  enum Pose : uint8_t { IDLE, LOOK, DOZE, WAVE, CURL, PROUD, CHASE, HOP,
                         FISH, BUBBLE, LOVE, FOCUS, PARTY, PRIVACY, PET, YARN, STARS };
  enum Light : uint8_t { OFF=0, RED=1, GREEN=2, GOLD=3, BLUE=4, PINK=5, AQUA=6 };
  uint8_t pixels[104] = {};
  uint8_t pose=IDLE, seq=0, left=0, right=0;
  uint8_t brightness=5, progress=0;
  int8_t gx=0, gy=0;
  uint32_t since=0, last=0;
  bool color=true;

  bool accept(const uint8_t *p, size_t n, uint32_t now) {
    if (n != 8 || p[0]!=1 || p[1]>STARS || p[5]<1 || p[5]>7 || p[7]>1) return false;
    bool stars=p[1]==STARS;
    if (stars ? (p[3]>13 || p[4]>7 || p[6]>103) : (p[3]>4 || p[4]>2 || p[6]>100)) return false;
    if (pose!=p[1] || seq!=p[2]) since=now;
    pose=p[1]; seq=p[2]; gx=int(p[3])-(stars?0:2); gy=int(p[4])-(stars?0:1);
    brightness=p[5]; progress=p[6]; color=p[7]!=0; last=now;
    return true;
  }

  void dot(int x, int y, int level=7) {
    if ((unsigned)x>=13 || (unsigned)y>=8) return;
    uint8_t &p=pixels[13*y+x];
    if (level>p) p=uint8_t(level);
  }

  void stamp(int x, int y, const char *art, int level=7) {
    int start=x;
    for (;*art;++art) {
      if (*art=='/') { x=start; ++y; continue; }
      if (*art=='#') dot(x,y,level);
      if (*art=='+') dot(x,y,(level+1)/2);
      ++x;
    }
  }

  void sparkle(int x, int y, int frame) {
    dot(x,y);
    if (frame%3!=0) {
      int b=frame%3==1 ? 6 : 2;
      dot(x-1,y,b); dot(x+1,y,b); dot(x,y-1,b); dot(x,y+1,b);
    }
  }

  void score(unsigned value) {
    static const char *const digit[]={
      "###/#.#/#.#/#.#/###",".#./##./.#./.#./###","###/..#/###/#../###",
      "###/..#/.##/..#/###","#.#/#.#/###/..#/..#","###/#../###/..#/###",
      "###/#../###/#.#/###","###/..#/.#./.#./.#.","###/#.#/###/#.#/###",
      "###/#.#/###/..#/###"};
    sparkle(value<10?3:2,3,1);
    if (value>=10) stamp(5,1,digit[value/10]);
    stamp(value<10?7:9,1,digit[value%10]);
    left=GOLD;
  }

  // Eight rows leave room for the ears, two large eyes and the W-shaped muzzle.
  enum Eyes { OPEN, HAPPY, CLOSED, WINK, STAR, SQUINT };
  void face(int x, int y, Eyes eyes, int dx=0, int dy=0, int glow=3) {
    stamp(x,y,".#.........#./.##.......##./+..+++++++..+/#...........#/#...........#/+#.........#+/..##.....##../....+###+",glow);
    for (int side : {-1,1}) {
      int a=x+6+side*3;
      int b=y+3;
      if (eyes==HAPPY) stamp(a-1,b,".#./#.#");
      else if (eyes==CLOSED || (eyes==WINK && side==1)) stamp(a-1,b+1,"+#+");
      else if (eyes==STAR) sparkle(a,b,1);
      else if (eyes==SQUINT) stamp(a-1,b,side>0 ? "..#/.#./..#" : "#../.#./#..");
      else {
        dot(a+dx,b+dy); dot(a+dx,b+1+dy);
        dot(a+dx-side,b+dy,2);
      }
      dot(a+side,y+5,3);
    }
    stamp(x+5,y+5,".#./#+#",5);
  }

  void night(uint32_t t, bool shield) {
    int dy=(t%3400)<1450 ? 1:0;
    stamp(0,1+dy,".#...#/.##++##+.++/.+....+##..+/#......#+..#/#.++.+.##..#/..######+##",4);
    dot(4,5+dy,7);
    if (shield) stamp(9,0,".#./#.#/###/###",4);
    else if (t%3100<2150) stamp(9,1-int((t/950)%2),"###/.#./###",t%3100<1400 ? 4:2);
  }

  static int bounce(uint32_t t) {
    static const int y[]={0,2,3,4,4,4,3,2,0,0,0,0};
    return y[(t/70)%12];
  }

  void tick(uint32_t now) {
    if (now-last>3800 && pose!=IDLE) {
      pose=IDLE; since=now; gx=gy=0;
    }
    memset(pixels,0,sizeof(pixels));
    left=right=OFF;
    const uint32_t t=now-since;
    const int frame=int((t/130)%240);
    const int pulse=frame%12<6 ? frame%6 : 5-frame%6;
    const bool blink=t%5110<130 || t%7783>7590;
    const int breath=(t%3400)<1600 ? 3:2;
    switch(pose) {
      case IDLE:
      case LOOK: {
        int lx=pose==LOOK ? gx : (t%8700>7550 ? 1 : t%6700>5750 ? -1:0);
        int ly=pose==LOOK ? gy : 0;
        face(lx/2,0,blink && t>400 ? CLOSED:OPEN,(lx>0)-(lx<0),ly,breath);
        if (pose==IDLE && t%13300>12300) sparkle(6,0,frame);
        break;
      }
      case DOZE:
      case PRIVACY:
        night(t,pose==PRIVACY); break;
      case WAVE: {
        face(-2,0,frame%9<6 ? WINK:OPEN);
        stamp(9,(frame%4<2)?2:4,".#./###/+#+/.#+");
        if (frame%4<2) {dot(9,0,4); dot(12,1,6);}
        left=frame%4<2?AQUA:OFF;
        break;
      }
      case CURL:
        if (t<320) face(0,frame,SQUINT);
        else {
          stamp(1,1,"..+#####+../.+#.....##./.#.#+..#+.#/#.........#/#.+##+..+##/+#....###../..+####+.",5);
          stamp(4,4,"+#+",7);
          dot(10-(frame%5)/2,4,7);
        }
        break;
      case PROUD:
        face(0,0,frame%7<4 ? HAPPY:STAR);
        sparkle(frame%6<3?1:11,1,frame);
        left=right=frame%7<4 ? GOLD:OFF;
        break;
      case CHASE: {
        int x=6+gx*2;
        int y=1+gy;
        face(0,1,OPEN,(gx>0)-(gx<0),-1);
        sparkle(x,y,frame);
        dot(x-(gx>0?2:-2),y+1,3);
        break;
      }
      case HOP: {
        int h=bounce(t);
        face(0,-h/2,h>=2 ? HAPPY:OPEN);
        stamp(3,7,"++...++",h>=2?2:5);
        if (h>=3) { dot(0,6); dot(12,6); left=AQUA; right=PINK; }
        break;
      }
      case FISH: {
        int step=frame%16;
        if (step<11) {
          stamp(11-step,2+(step%4<2),".+##+..#/#.#####+/#######./.#####+#/..++....",7);
          dot(6-step,2-(step%3),4);
          dot(8-step,3,3);
          right=AQUA;
        } else face(0,0,HAPPY);
        break;
      }
      case BUBBLE: {
        face(-1,1,WINK);
        for (int i=0;i<3;i++) {
          int h=(frame+i*4)%12;
          if (h<9) stamp(7+h/3,6-h,h<4?"+#":" .#./#.#/.#.",6);
        }
        right=frame%8<4?BLUE:AQUA; break;
      }
      case LOVE: {
        if (pulse<2) stamp(3,1,".##.##./#######/#######/.#####./..###../...#...",6);
        else stamp(1,0,".###...###./##+##.#####/#+#########/###########/.#########./..#######../....###..../.....#.....",pulse+2);
        if (pulse>=2) left=right=PINK;
        break;
      }
      case FOCUS:
        // Two pupils above an open book. The lower edge fills as time passes.
        stamp(1,0,".#.......#./+##+++++##+",3);
        stamp(2,2,blink?"+++...+++":frame%20<10?"##....##.":".##....##");
        stamp(0,4,"+####...####+/#....###....#/.####.#.####.",4);
        for (int i=0;i<13;i++) dot(i,7,(i*100<progress*13)?7:1);
        break;
      case PARTY:
        if (progress && t>=1820) {
          score(progress-1);
          break;
        }
        for (int i=0;i<3;i++) {
          int k=(frame+i*4)%11, x=2+4*i, y=2+i%2;
          if (k<4) dot(x,7-k);
          else if (k<7) sparkle(x,y,k);
          else for (int j=-1;j<=1;j+=2) {
            dot(x+2*j,y+k-7,10-k); dot(x+j,y-1,10-k);
          }
        }
        left=frame%6<3?GOLD:AQUA; right=frame%6<3?PINK:OFF;
        break;
      case PET:
        face(0,frame%6<3 ? 0:1,HAPPY);
        stamp(1+frame%8,0,"#.#/+#.",6);
        if (frame%6<3) left=PINK;
        break;
      case STARS: {
        // Field 6 addresses the star. Column 13 means there is no hand.
        sparkle(progress%13,progress/13,1+(frame/2)%2);
        if (gx<13) {
          dot(gx,gy,7);
          dot(gx-1,gy+1,3);
          dot(gx+1,gy+1,3);
        }
        if (t<300) left=right=GOLD;
        break;
      }
      case YARN: {
        const int ramp=frame%18;
        int x=ramp<10 ? ramp : 18-ramp;
        int y=4-bounce(t);
        stamp(x,y,(frame%2)?".##./##+#/#+##/.##.":".##./#+##/##+#/.##.");
        dot(x+2,7,2);
        if (x<3) left=GOLD;
        if (x>6) right=GOLD;
        break;
      }
    }
    if (!color) left=right=OFF;
    for (uint8_t &p:pixels) p=(p*brightness+5)/7;
  }
};
