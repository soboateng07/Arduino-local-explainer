#include <stdio.h>

#define PI 3.141592653589793

float area(float radius) {
    return PI * radius * radius;
}

int main() {
    printf("The area of the circle is: %.1f\n", area(1.128379));
    return 0;
}
