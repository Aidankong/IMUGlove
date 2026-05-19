#ifndef    _TIMER_H
#define    _TIMER_H

#include "stm32f10x.h"
#include "sys.h"
#include "usart.h"

void TIM3_Cap_Init(u16 arr,u16 psc);
void TIM4_Cap_Init(u16 arr,u16 psc);
void TIM2_PWM_Init(u16 arr,u16 psc);
void TIM3_PWM_Init(u16 arr,u16 psc);

#endif
