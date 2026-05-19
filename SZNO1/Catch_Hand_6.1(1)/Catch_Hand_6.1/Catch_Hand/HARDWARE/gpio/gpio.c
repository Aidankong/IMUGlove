#include "gpio.h"

void BoostEn_Init(void)//pb12 boost en
{

    RCC->APB2ENR|=1<<3;     //使能PORTB时钟

	GPIOB->CRH&=0XFFF0FFFF;	//PB12设置成输入，默认下拉	  
	GPIOB->CRH|=0X00030000; 
	  				   
	GPIOB->BSRR|=1<<12;	   
    
}


