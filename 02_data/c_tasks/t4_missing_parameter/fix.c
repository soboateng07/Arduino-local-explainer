#include <stdio.h>

float toCelsius(float fahrenheit) {
    return (fahrenheit - 32) * 5.0 / 9.0;
}

int main(void) {
    printf("%.1f\n", toCelsius(212));
    return 0;
}
