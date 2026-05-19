#include "timer.h"

void TIM2_PWM_Init(u16 arr,u16 psc)   //试着重印向01
{		 					 
	//此部分需手动修改IO口设置
	RCC->APB1ENR|=1<<0; 	//TIM2时钟使能    
    RCC->APB2ENR|=1<<2;     //使能PA
    RCC->APB2ENR|=1<<0;     //开启辅助时钟	   afioen位启动  
    
    GPIOA->CRL&=0XFFFF0000;	//PA0-3 清除原来的配置        
	GPIOA->CRL|=0X0000BBBB;	//PA0-3 复用功能输出 	  	

    
	  
	AFIO->MAPR&=0XFFFFcFF;  //清除MAPR的[9:8] 
    AFIO->MAPR|=0<<8; //没用
	
	TIM2->ARR=arr;			//设定计数器自动重装值  
	TIM2->PSC=psc;			//预分频器不分频  
	
	TIM2->CCMR1|=7<<12;  	//CH2 PWM2模式
    TIM2->CCMR1|=7<<4;      //CH1 PWM2模式
    TIM2->CCMR2|=7<<12;  	//CH4 PWM2模式
    TIM2->CCMR2|=7<<4;      //CH3 PWM2模式
    
    TIM2->CCMR1|=1<<3;  	//CH1预装载使能	
	TIM2->CCMR1|=1<<11; 	//CH2预装载使能	
    TIM2->CCMR2|=1<<3;  	//CH3预装载使能	
	TIM2->CCMR2|=1<<11; 	//CH4预装载使能  
    
	TIM2->CCER|=1<<4;   	//  CCER->CCXE    CHx输出使能	 
    TIM2->CCER|=1<<0;
    TIM2->CCER|=1<<8;
    TIM2->CCER|=1<<12;
    
	TIM2->CR1=0x0080;   	//ARPE使能     预装载寄存器使能 只有更新事件才把ARR预装载寄存器内的值输入到真正发挥作用的ARR影子寄存器内 
	TIM2->CR1|=0x01;    	//使能定时器3 											  
}  	 


void TIM3_Cap_Init(u16 arr,u16 psc)
{		 
	RCC->APB1ENR|=1<<1;   	//TIM3 时钟使能 
	RCC->APB2ENR|=1<<2;    	//使能PORTA时钟  
	 
	GPIOA->CRL&=0X00FFFFFF;	//PA67 清除之前设置  
	GPIOA->CRL|=0X88000000;	//PA67 输入   
	GPIOA->ODR&=0<<7;		//PA7 下拉
    GPIOA->ODR&=0<<6;		//PA6 下拉
	  
 	TIM3->ARR=arr;  		//设定计数器自动重装值   
	TIM3->PSC=psc;  		//预分频器 

	TIM3->CCMR1|=1<<0;		//CC1S=01 	选择输入端 IC1映射到TI1上
    TIM3->CCMR1|=1<<8;      //
    
 	TIM3->CCMR1|=0<<4; 		//IC1F=0000 配置输入滤波器 不滤波
    TIM3->CCMR1|=0<<12; 	//IC2F=0000 配置输入滤波器 不滤波
    
    TIM3->CCMR1|=0<<2; 	    //IC1PS=00 	配置输入分频,不分频 
 	TIM3->CCMR1|=0<<10; 	//IC2PS=00 	配置输入分频,不分频 

	TIM3->CCER|=0<<1; 		//CC1P=0	上升沿捕获
    TIM3->CCER|=0<<5; 		//CC2P=0	上升沿捕获
    
	TIM3->CCER|=1<<0; 		//CC1E=1 	允许捕获计数器的值到捕获寄存器中
    TIM3->CCER|=1<<4; 		//CC2E=1 	允许捕获计数器的值到捕获寄存器中

	TIM3->DIER|=3<<1;   	//允许捕获1/2中断				
	TIM3->DIER|=1<<0;   	//允许更新中断	
	TIM3->CR1|=0x01;    	//使能定时器2
    
	MY_NVIC_Init(1,3,TIM3_IRQn,2);//抢占2，子优先级0，组2	   
}

void TIM4_Cap_Init(u16 arr,u16 psc)
{		 
   
	RCC->APB1ENR|=1<<2;   	//TIM4 时钟使能 
	RCC->APB2ENR|=1<<3;    	//使能PORTB时钟  
	 
	GPIOB->CRL&=0X00FFFFFF;	//PA67 清除之前设置  
	GPIOB->CRL|=0X88000000;	//PA67 输入   
	GPIOB->ODR&=0<<7;		//PA7 下拉
    GPIOB->ODR&=0<<6;		//PA6 下拉
	  
 	TIM4->ARR=arr;  		//设定计数器自动重装值   
	TIM4->PSC=psc;  		//预分频器 

	TIM4->CCMR1|=1<<0;		//CC1S=01 	选择输入端 IC1映射到TI1上
    //TIM4->CCMR1|=1<<8;      //
    
 	TIM4->CCMR1|=0<<4; 		//IC1F=0000 配置输入滤波器 不滤波
    //TIM4->CCMR1|=0<<12; 	//IC2F=0000 配置输入滤波器 不滤波
    
    TIM4->CCMR1|=0<<2; 	    //IC1PS=00 	配置输入分频,不分频 
 	//TIM4->CCMR1|=0<<10; 	//IC2PS=00 	配置输入分频,不分频 

	TIM4->CCER|=0<<1; 		//CC1P=0	上升沿捕获
    //TIM4->CCER|=0<<5; 		//CC2P=0	上升沿捕获
    
	TIM4->CCER|=1<<0; 		//CC1E=1 	允许捕获计数器的值到捕获寄存器中
    //TIM4->CCER|=1<<4; 		//CC2E=1 	允许捕获计数器的值到捕获寄存器中

	TIM4->DIER|=1<<1;   	//允许捕获1/2中断				
	TIM4->DIER|=1<<0;   	//允许更新中断    	
    
	TIM4->CR1|=0x01;    	//使能定时器2
    
	MY_NVIC_Init(1,2,TIM4_IRQn,2);//抢占2，子优先级0，组2	   
}


u16 Tim4CH1PulCnt,Tim3CH1PulCnt,M1_FeedBack,M2_FeedBack;

//u16 Tim3CH2PulCnt;u16 Tim4CH2PulCnt;

u8 M1ForwardOrNot=0,M2ForwardOrNot=0;
u32 Distance_HorizontalWalk;
void TIM4_IRQHandler(void)//捕获中断、更新中断共用一个服务函数
{ 	
    u16 tsr;	    

	tsr=TIM4->SR;
    
    
    if(tsr&0x02)
    {
          
        if(PBin(7)==1)
        {
            M2ForwardOrNot=1;
        }
        else M2ForwardOrNot=0;
        
        Tim4CH1PulCnt++;
        
//        if(PBin(7)==1)
//        {
//            M2ForwardOrNot=1;Tim4CH1PulCnt++;
//        }
//        else 
//        {
//            M2ForwardOrNot=0;Tim4CH1PulCnt--;
//        }
        
    }
    
    if(tsr&0x01)
    {
        
        
      //  printf("TIM4CH1清零前的值：%d \n",Tim4CH1PulCnt);
        M2_FeedBack=Tim4CH1PulCnt;
        //printf("  M2_FeedBack= %d  \r\n",M2_FeedBack);
        Tim4CH1PulCnt=0;
        
    }
    
    TIM4->SR&=0X0;//清除中断标志位 	  
    
}

void TIM3_IRQHandler(void)//捕获中断、更新中断共用一个服务函数
{ 	
    u16 tsr;	    

	tsr=TIM3->SR;

    
    if(tsr&0x02)
    {
          
        if(PAin(7)==1)
        {
            M1ForwardOrNot=1;
        }
        else M1ForwardOrNot=0;
        
        Tim3CH1PulCnt++;
    
    }
    
    if(tsr&0x01)
    {
        

      //  printf("TIM4CH1清零前的值：%d \n",Tim4CH1PulCnt);
        M1_FeedBack=Tim3CH1PulCnt;
		//printf("  M1_FeedBack= %d  \r\n",M1_FeedBack);
        Tim3CH1PulCnt=0;
            
    }
    
    TIM3->SR&=0X0;//清除中断标志位 	  
    
}






