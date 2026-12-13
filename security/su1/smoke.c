#include <stdio.h>
#include <string.h>
extern const char *XML_ExpatVersion(void);
extern unsigned int png_access_version_number(void);
int main(void) {
 printf("%s png %u\n", XML_ExpatVersion(), png_access_version_number());
 return strcmp(XML_ExpatVersion(), "expat_2.11.0") || png_access_version_number()!=10659;
}
