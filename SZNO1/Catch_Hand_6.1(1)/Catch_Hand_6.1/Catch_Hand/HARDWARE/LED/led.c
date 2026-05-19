#include "led.h"

 
//LED IO初始化
void LED_Init(void)
{
	RCC->APB2ENR|=1<<3;    //使能PORTB时钟
	   	 
	GPIOB->CRL &= 0X000FFFFF;//
	GPIOB->CRL |= 0X33300000;//PB5,6,7  设置为推挽输出   	 
    GPIOB->ODR &= ~(7<<5);   //PB5,6,7  初始值为低电平，灯亮
    

}






