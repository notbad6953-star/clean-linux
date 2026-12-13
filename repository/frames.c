// Read frame durations in milliseconds from stdin. No GPU access is required.
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

static int compare(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

__attribute__((target_clones("default","arch=x86-64-v3","arch=x86-64-v4")))
static double mean(const double *frames, size_t n) {
    double sum = 0;
    for (size_t i = 0; i < n; i++) sum += frames[i];
    return sum / n;
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--version")) {
        puts("Clean Linux Frame Stats " VERSION);
        return 0;
    }
    size_t n = 0, capacity = 4096;
    double *frames = malloc(capacity * sizeof(*frames));
    if (!frames) return 1;
    double value;
    while (scanf("%lf", &value) == 1) {
        if (value <= 0 || !isfinite(value)) return 2;
        if (n == capacity) {
            if (capacity >= 16777216) return 2;
            capacity *= 2;
            frames = realloc(frames, capacity * sizeof(*frames));
            if (!frames) return 1;
        }
        frames[n++] = value;
    }
    if (!feof(stdin) || !n) {
        fputs("Provide positive frame times in milliseconds, separated by spaces or lines.\n", stderr);
        return 2;
    }
    qsort(frames, n, sizeof(*frames), compare);
    double avg = mean(frames, n);
    printf("%zu frames, %.2f FPS, %.2f ms average, %.2f ms P99\n",
           n, 1000 / avg, avg, frames[(99*n-1)/100]);
    free(frames);
    return 0;
}
