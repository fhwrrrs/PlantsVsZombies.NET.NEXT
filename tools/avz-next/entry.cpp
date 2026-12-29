// Link this entry point with a trusted, unchanged AvZ 1 script which defines void Script().
#include <avz.h>
void Script();
int main() { Script(); return AvZ::Next::write(std::cout,std::cerr) ? 0 : 2; }
