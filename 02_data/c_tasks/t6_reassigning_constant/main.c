#include <stdio.h>

int doubled(const int n) {
    n = n * 2;
    return n;
}

int main(void) {
    printf("%d\n", doubled(21));
    return 0;
}
