#ifndef   _EXTI_H
#define   _EXTI_H	 
#include "sys.h"
#include "delay.h" 
#include "led.h" 
#include "key.h"
#include "loop.h"

#define KEY1    PBin(0)
#define KEY2    PBin(1)
#define KEY3    PAin(4)
#define KEY4    PAin(5)
extern u8 Lock;


void EXTIX_Init(void);//外部中断初始化	
void KeyExti_Init(void);
#endif

























