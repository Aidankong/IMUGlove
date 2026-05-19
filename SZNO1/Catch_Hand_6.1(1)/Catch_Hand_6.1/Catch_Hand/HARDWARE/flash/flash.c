#include "flash.h"

void FLASH_WriteMoreData(uint32_t startAddress,uint16_t *writeData,uint16_t countToWrite)
{    
    uint32_t offsetAddress=startAddress - FLASH_BASE;               //????0X08000000????????
    uint32_t sectorPosition=offsetAddress/SECTOR_SIZE;            //??????,??STM32F103VET6?0~255
    uint32_t sectorStartAddress=sectorPosition*SECTOR_SIZE+FLASH_BASE;    //????????
    uint16_t dataIndex;
    
    if(startAddress<FLASH_BASE||((startAddress+countToWrite*2)>=(FLASH_BASE + SECTOR_SIZE * FLASH_SIZE)))
    {
        return;//????
    }
    FLASH_Unlock();         //?????
    
    FLASH_ErasePage(sectorStartAddress);//??????
  
    for(dataIndex=0;dataIndex<countToWrite;dataIndex++)
    {
        FLASH_ProgramHalfWord(startAddress+dataIndex*2,writeData[dataIndex]);
    }
  
    FLASH_Lock();//?????
}

//?????????(16???)
uint16_t FLASH_ReadHalfWord(uint32_t address)
{
    return *(__IO uint16_t*)address; 
}

//?????????????
void FLASH_ReadMoreData(uint32_t startAddress,uint16_t *readData,uint16_t countToRead)
{
    uint16_t dataIndex;
    for(dataIndex=0;dataIndex<countToRead;dataIndex++)
    {
        readData[dataIndex]=FLASH_ReadHalfWord(startAddress+dataIndex*2);
    }
}

/*²âÊÔÊ¹ÓÃ*/
void write_to_flash(void)
{
    u16 buff[12];
    u16 count_len = 12;
    FLASH_WriteMoreData(FlashAddress,buff,count_len);
}

void read_from_flash(void)
{
    u16 buff[12];
    u16 count_len = 12;
    FLASH_WriteMoreData(FlashAddress,buff,count_len);

 }
