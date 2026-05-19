#ifndef __LED_H
#define __LED_H	 
#include "sys.h"
#include "system.h"

//LED端口定义
#define LED0 PBout(7)
#define LED1 PBout(6)
#define LED2 PBout(5)

void LED_Init(void);	//初始化	

#endif

















