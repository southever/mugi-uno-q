// Record a few short samples from the same embedded renderer for the offline demo.
#include "../pet/sketch/Mugi.h"
#include <cstdio>
int main() {
  printf("[");
  for (unsigned pose=0;pose<=Mugi::YARN;pose++) {
    Mugi pet;
    uint8_t msg[]={1,(uint8_t)pose,1,2,1,7,(uint8_t)(pose==Mugi::FOCUS?55:0),1};
    printf("%s[",pose?",":"");
    for (int i=0;i<64;i++) {
      int t=i*130;
      pet.accept(msg,8,t); pet.tick(t);
      printf("%s\"%d%d",i?",":"",pet.left,pet.right);
      for(auto col:pet.pixels)printf("%d",col);
      printf("\"");
    }
    printf("]");
  }
  printf(",[");
  for (int score=0;score<100;score++) {
    Mugi pet;
    uint8_t msg[]={1,Mugi::PARTY,1,2,1,7,(uint8_t)(score+1),1};
    pet.accept(msg,8,0); pet.tick(1920);
    printf("%s\"%d%d",score?",":"",pet.left,pet.right);
    for (auto col:pet.pixels) printf("%d",col);
    printf("\"");
  }
  puts("]]");
}
