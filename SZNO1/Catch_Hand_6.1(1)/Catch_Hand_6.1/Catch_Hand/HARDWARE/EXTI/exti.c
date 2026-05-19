#include "exti.h"


void KeyExti_Init(void)// 电路板用的
{

    RCC->APB2ENR|=1<<2;     //使能PORTA时钟
	RCC->APB2ENR|=1<<3;     //使能PORTB时钟
	GPIOA->CRL&=0XFF00FFFF;	//PA0设置成输入，默认下拉	  
	GPIOA->CRL|=0X00880000; 
    GPIOA->ODR|=3<<4;
	  
	GPIOB->CRL&=0XFFFFFF00;	//
	GPIOB->CRL|=0X00000088; 				   
	GPIOB->ODR|=3<<0;	   	//
}


//KEY1   Pb0   中断0             KEY2    Pb1   中断1              KEY3    Pa4    中断2             KEY4    PA5  中断3




u8 Lock=0;
void EXTI0_IRQHandler(void)
{

	
    if(Lock==0){

	      
        Lock=1;
        printf("0000");
    }
	EXTI->PR=1<<0;  //清除LINE0上的中断标志位  
}

void EXTI1_IRQHandler(void)
{

	LED1=~LED1;
	LED2=~LED2;
	
    if(Lock==0){
 	      
        Lock=1;
        printf("1111");
   }
  
    EXTI->PR=1<<1;  //清除LINE2上的中断标志位  
}


void EXTI4_IRQHandler(void)
{

	LED1=~LED1;
	LED2=~LED2;
	
    if(Lock==0)
	{
		 
        Lock=1;
        printf("4444");
    }
  
	EXTI->PR=1<<4;              //清除LINE3上的中断标志位  
}

void EXTI9_5_IRQHandler(void)
{

	LED1=~LED1;
	LED2=~LED2;
	
    if(Lock==0){
	  Lock=1;
      printf("9595");
    }
	
    EXTI->PR=1<<5;              //清除LINE4上的中断标志位
}		   




void EXTIX_Init(void)
{
	//KEY_Init();
    
	Ex_NVIC_Config(GPIO_B,0,FTIR); 	//上升沿触发
	Ex_NVIC_Config(GPIO_B,1,FTIR); 	//下降沿触发
	Ex_NVIC_Config(GPIO_A,4,FTIR); 	//下降沿触发
 	Ex_NVIC_Config(GPIO_A,5,FTIR); 	//下降沿触发
	MY_NVIC_Init(2,3,EXTI0_IRQn,2);	//抢占2，子优先级3，组2
	MY_NVIC_Init(2,2,EXTI1_IRQn,2);	//抢占2，子优先级2，组2	   
	MY_NVIC_Init(2,1,EXTI4_IRQn,2);	//抢占2，子优先级1，组2	   
	MY_NVIC_Init(2,0,EXTI9_5_IRQn,2);	//抢占2，子优先级0，组2	   
}












