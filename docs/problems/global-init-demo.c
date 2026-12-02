#include <stdio.h>

int initialized_global = 42;
int zero_global;
const int const_global = 17;

static int next_value(void)
{
    static int local_counter = 3;
    return local_counter++;
}

int main(void)
{
    int first = next_value();
    int second = next_value();
    printf("initialized=%d zero=%d const=%d static_local=%d,%d\n",
           initialized_global, zero_global, const_global, first, second);
    return !(initialized_global == 42 && zero_global == 0 &&
             const_global == 17 && first == 3 && second == 4);
}
