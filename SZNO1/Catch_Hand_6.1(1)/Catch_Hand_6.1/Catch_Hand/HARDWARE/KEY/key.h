#ifndef __KEY_H
#define __KEY_H	 
#include "system.h"



typedef enum 
{
	Key_Mode_None = 0,
	Key_Mode_Long_Press = 1,
	Key_Mode_Short_Press = 2
}Key_Mode_t;

typedef enum
{
	Key_None=0,
	Key_Add_Person,
	Key_Del_Person,
	Key_Del_Admin
}Key_Function_t; 

void Key_Init(void);


#endif
