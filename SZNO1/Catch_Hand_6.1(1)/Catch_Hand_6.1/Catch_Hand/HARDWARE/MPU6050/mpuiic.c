#include "mpuiic.h"
#include "delay.h"

void MPU_SDA_OUT(u8 x){
	switch(x){
        case 1:MPU_SDA1_OUT();break;
        case 2:MPU_SDA2_OUT();break;
		case 3:MPU_SDA3_OUT();break;
		case 4:MPU_SDA4_OUT();break;
		case 5:MPU_SDA5_OUT();break;
		case 6:MPU_SDA6_OUT();break;		
	}
}

void MPU_SDA_IN(u8 x){
	switch(x){
        case 1:MPU_SDA1_IN();break;
        case 2:MPU_SDA2_IN();break;
		case 3:MPU_SDA3_IN();break;
		case 4:MPU_SDA4_IN();break;
		case 5:MPU_SDA5_IN();break;
		case 6:MPU_SDA6_IN();break;		
	}
}

void MPU_SCL_OUT(u8 x){
	switch(x){
        case 1:MPU_SCL1_OUT();break;
        case 2:MPU_SCL2_OUT();break;
		case 3:MPU_SCL3_OUT();break;
		case 4:MPU_SCL4_OUT();break;
		case 5:MPU_SCL5_OUT();break;
		case 6:MPU_SCL6_OUT();break;		
	}
}


//返回1，输入错误
//返回0，输入无误，函数顺利跑完
u8 SET_SDA_Vltg(u8 x,u8 voltage){//设置SDA脚的电压
	IS_RIGHT_PARAM( IS_NUMBER_VOLT(voltage) );
	IS_RIGHT_PARAM( IS_SDA_NUM(x) );
	if(voltage){
        switch(x){
		    case 1:MPU_IIC_SDA1=1;break;
            case 2:MPU_IIC_SDA2=1;break;
	    	case 3:MPU_IIC_SDA3=1;break;
		    case 4:MPU_IIC_SDA4=1;break;
	    	case 5:MPU_IIC_SDA5=1;break;
		    case 6:MPU_IIC_SDA6=1;break;	
		
		}
	
	}else{
	    switch(x){
		    case 1:MPU_IIC_SDA1=0;break;
            case 2:MPU_IIC_SDA2=0;break;
	    	case 3:MPU_IIC_SDA3=0;break;
		    case 4:MPU_IIC_SDA4=0;break;
	    	case 5:MPU_IIC_SDA5=0;break;
		    case 6:MPU_IIC_SDA6=0;break;		
		}	
	}
	return 0;
} 

//返回1，输入错误
//返回0，输入无误，函数顺利跑完
u8 SET_SCL_Vltg(u8 x,u8 voltage){//设置SCL脚的电压
	IS_RIGHT_PARAM( IS_NUMBER_VOLT(voltage) );
	IS_RIGHT_PARAM( IS_SDA_NUM(x) );   //与SDA同，都是123456
	if(voltage){
        switch(x){
		    case 1:MPU_IIC_SCL1=1;break;
            case 2:MPU_IIC_SCL2=1;break;
	    	case 3:MPU_IIC_SCL3=1;break;
		    case 4:MPU_IIC_SCL4=1;break;
	    	case 5:MPU_IIC_SCL5=1;break;
		    case 6:MPU_IIC_SCL6=1;break;			
		}	
	}else{
	    switch(x){
		    case 1:MPU_IIC_SCL1=0;break;
            case 2:MPU_IIC_SCL2=0;break;
	    	case 3:MPU_IIC_SCL3=0;break;
		    case 4:MPU_IIC_SCL4=0;break;
	    	case 5:MPU_IIC_SCL5=0;break;
		    case 6:MPU_IIC_SCL6=0;break;		
		}	
	}
	return 0;
} 


//返回1，读取SDA为1
//返回0，读取SDA为0
u8 READ_SDA_Vltg(u8 x){//读取SDA脚的电压
	
	IS_RIGHT_PARAM( IS_SDA_NUM(x) );
	
	switch(x){
		    case 1:if(MPU_READ_SDA1==1) return 1;
				   else return 0;
				   break; //该语句不会被抵达，unreachable
            case 2:if(MPU_READ_SDA2==1) return 1;
				   else return 0;
				   break;
	    	case 3:if(MPU_READ_SDA3==1) return 1;
				   else return 0;
				   break;
		    case 4:if(MPU_READ_SDA4==1) return 1;
				   else return 0;
				   break;
	    	case 5:if(MPU_READ_SDA5==1) return 1;
				   else return 0;
				   break;
		    case 6:if(MPU_READ_SDA6==1) return 1;
				   else return 0;
				   break;	
		}
	
}
//MPU IIC 延时函数
void MPU_IIC_Delay(void) {
	delay_us(2);
}
//初始化IIC
u8 MPU_IIC_Init(u8 x) {
	IS_RIGHT_PARAM(IS_SDA_NUM(x));
	RCC->APB2ENR|=3<<2;		//先使能外设IO PORTB PORTA时钟    MPU_SDA6_OUT();
    
	switch(x){
	    case 6:
			MPU_SDA6_OUT();//SDA线IO口配置为  输出
			MPU_SCL6_OUT();//SCL线IO口配置为  输出
		    MPU_IIC_SDA6=1;//SDA拉高
            MPU_IIC_SCL6=1;//SCL拉高 
		    break;
	    case 5:
			MPU_SDA5_OUT();//SDA线IO口配置为  输出
			MPU_SCL5_OUT();//SCL线IO口配置为  输出
		    MPU_IIC_SDA5=1;//SDA拉高
            MPU_IIC_SCL5=1;//SCL拉高 
		    break;
	    case 4:
			MPU_SDA4_OUT();//SDA线IO口配置为  输出
			MPU_SCL4_OUT();//SCL线IO口配置为  输出
		    MPU_IIC_SDA4=1;//SDA拉高
            MPU_IIC_SCL4=1;//SCL拉高 
		    break;
        case 3:
			MPU_SDA3_OUT();//SDA线IO口配置为  输出
			MPU_SCL3_OUT();//SCL线IO口配置为  输出
		    MPU_IIC_SDA3=1;//SDA拉高
            MPU_IIC_SCL3=1;//SCL拉高 
		    break;
		case 2:
			MPU_SDA2_OUT();//SDA线IO口配置为  输出
			MPU_SCL2_OUT();//SCL线IO口配置为  输出
		    MPU_IIC_SDA2=1;//SDA拉高
            MPU_IIC_SCL2=1;//SCL拉高 
		    break;
		case 1:
			MPU_SDA1_OUT();//SDA线IO口配置为  输出
			MPU_SCL1_OUT();//SCL线IO口配置为  输出
		    MPU_IIC_SDA1=1;//SDA拉高
            MPU_IIC_SCL1=1;//SCL拉高 
		    break;
	
	}
	 
      
        
        
        
    
	
	  
}


//产生IIC起始信号
void MPU_IIC_Start(u8 x) {
	MPU_SDA_OUT(x);     //sda线输出
	SET_SDA_Vltg(x,1);
	SET_SCL_Vltg(x,1);
	
	MPU_IIC_Delay();
	SET_SDA_Vltg(x,0);//START:when CLK is high,DATA change form high to low
	MPU_IIC_Delay();
	SET_SCL_Vltg(x,0);;//钳住I2C总线，准备发送或接收数据
}
//产生IIC停止信号
void MPU_IIC_Stop(u8 x) {
	MPU_SDA_OUT(x);//sda线输出
	SET_SCL_Vltg(x,0);
	SET_SDA_Vltg(x,0);//STOP:when CLK is high DATA change form low to high
	MPU_IIC_Delay();
	
	SET_SCL_Vltg(x,1);
	SET_SDA_Vltg(x,1);//发送I2C总线结束信号
	MPU_IIC_Delay();
}
//主机等待从机的应答信号到来（这个过程中主机仍然控制SCLK）
//返回值：1，接收应答失败，超出时间
//        0，接收应答成功
u8 MPU_IIC_Wait_Ack(u8 x) {
	u8 ucErrTime=0;
	MPU_SDA_IN(x);      //SDA设置为输入
	SET_SDA_Vltg(x,1);     //设置SDA脚对应的ODR位，此时为上拉输入
	MPU_IIC_Delay();
	SET_SCL_Vltg(x,1);
	MPU_IIC_Delay();
	while(READ_SDA_Vltg(x)) {   //等待SDA脚被拉低，一旦规定时间内拉低，则判定为接受到ACK
		ucErrTime++;
		if(ucErrTime>250) {
			MPU_IIC_Stop(x);
			return 1;
		}
	}
	SET_SCL_Vltg(x,0);     //SCLK输出0
	return 0;
}
//产生ACK应答
void MPU_IIC_Ack(u8 x) {
	SET_SCL_Vltg(x,0);
	MPU_SDA_OUT(x);
	SET_SDA_Vltg(x,0);
	MPU_IIC_Delay();
	SET_SCL_Vltg(x,1);
	MPU_IIC_Delay();
	SET_SCL_Vltg(x,0);
}

//不产生ACK应答
void MPU_IIC_NAck(u8 x) {
	SET_SCL_Vltg(x,0);
	MPU_SDA_OUT(x);                               https://account.cnblogs.com/signup
	SET_SDA_Vltg(x,1);
	MPU_IIC_Delay();
	SET_SCL_Vltg(x,1);
	MPU_IIC_Delay();
	SET_SCL_Vltg(x,0);
}
//IIC发送一个字节
//返回从机有无应答
//1，有应答
//0，无应答
void MPU_IIC_Send_Byte(u8 txd,u8 x) {
	u8 t;
	MPU_SDA_OUT(x);
	SET_SCL_Vltg(x,0);//拉低时钟开始数据传输
	for(t=0; t<8; t++) {
		SET_SDA_Vltg(x,(txd&0x80)>>7);//只看txd的右数第八位
		txd<<=1;                      //左移一位，对8bits的传输顺序是从左到右
		SET_SCL_Vltg(x,1);
		MPU_IIC_Delay();
		SET_SCL_Vltg(x,0);
		MPU_IIC_Delay();
	}
}
//读1个字节，ack=1时，发送ACK，ack=0，发送nACK
u8 MPU_IIC_Read_Byte(unsigned char ack,u8 x) {
	unsigned char i,receive=0;
	MPU_SDA_IN(x);//SDA设置为输入
	for(i=0; i<8; i++ ) {
		SET_SCL_Vltg(x,0);
		MPU_IIC_Delay();
		SET_SCL_Vltg(x,1);
		receive<<=1;
		if(READ_SDA_Vltg(x))  receive++ ;   //SCLK=1后，SDATA脚开始读取电平高低
		MPU_IIC_Delay();
	}
	if (!ack)
		MPU_IIC_NAck(x);//发送nACK
	else
		MPU_IIC_Ack(x); //发送ACK
	
	return receive;
}





