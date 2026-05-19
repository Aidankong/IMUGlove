#include "key.h"

//Õâ¸öcÎÄ¼þ»¹Ã»ÓÐ±»µ÷ÓÃµÄº¯Êý

void KeyInit(){
      
    
    ;
}

static void NVIC_Configuration()
{
    NVIC_InitTypeDef NVIC_InitStructure;

    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2);           //??NVIC??????1

    NVIC_InitStructure.NVIC_IRQChannel = EXTI9_5_IRQn;        //???:[9:5],??“stm32f10x.h”?
    NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority = 1; //?????:1
    NVIC_InitStructure.NVIC_IRQChannelSubPriority = 1;        //????:1
    NVIC_InitStructure.NVIC_IRQChannelCmd = ENABLE;           //??????
    NVIC_Init(&NVIC_InitStructure);
}

void KEY_Configuration()
{
    GPIO_InitTypeDef GPIO_InitStructure;                      //??GPIO_InitTypeDef???

    RCC_APB2PeriphClockCmd( RCC_APB2Periph_GPIOB | \
                            RCC_APB2Periph_AFIO, ENABLE);     //??GPIOB???????                   
    GPIO_InitStructure.GPIO_Pin = GPIO_Pin_5;                 //??GPIO_Pin_8
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IPD;             //????????
    GPIO_Init(GPIOB, &GPIO_InitStructure);                    //???????
	
	GPIO_InitStructure.GPIO_Pin = GPIO_Pin_6;                 //??GPIO_Pin_8
    GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IPD;             //????????
    GPIO_Init(GPIOB, &GPIO_InitStructure);                    //???????
}
/*ÖÐ¶Ï´¦Àíº¯Êý*/

void Key_Init()
    

{
	EXTI_InitTypeDef EXTI_InitStructure;   
    KEY_Configuration();

    GPIO_EXTILineConfig(GPIO_PortSourceGPIOB, GPIO_PinSource5); //??EXTI???                                                                                         
    EXTI_InitStructure.EXTI_Line = EXTI_Line5;               //?????
    EXTI_InitStructure.EXTI_Mode = EXTI_Mode_Interrupt;      //EXTI?????
    EXTI_InitStructure.EXTI_Trigger = EXTI_Trigger_Rising;  //?????
    EXTI_InitStructure.EXTI_LineCmd = ENABLE;                //????
	EXTI_Init(&EXTI_InitStructure);
	
	GPIO_EXTILineConfig(GPIO_PortSourceGPIOB, GPIO_PinSource6); //??EXTI???                                                                                         
    EXTI_InitStructure.EXTI_Line = EXTI_Line6;               //?????
    EXTI_InitStructure.EXTI_Mode = EXTI_Mode_Interrupt;      //EXTI?????
    EXTI_InitStructure.EXTI_Trigger = EXTI_Trigger_Falling;  //?????
    EXTI_InitStructure.EXTI_LineCmd = ENABLE;                //????
	
    EXTI_Init(&EXTI_InitStructure); 

    NVIC_Configuration();                                    //??NVIC??                                                                                    
}


