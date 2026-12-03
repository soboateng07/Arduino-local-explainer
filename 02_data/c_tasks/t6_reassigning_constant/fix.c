#include <stdio.h>

int doubled(const int n) {
    return n * 2;
}

int main(void) {
    printf("%d\n", doubled(21));
    return 0;
}
