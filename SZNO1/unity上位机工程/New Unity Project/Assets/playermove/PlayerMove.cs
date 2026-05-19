using UnityEngine;
using System.Collections;

public class PlayerMove : MonoBehaviour {
	
	//定义移动的速度
	public float MoveSpeed = 2f;
	public float JumpSpeed = 20f;
	//定义旋转的速度
	public float RotateSpeed = 20f;
	public int 	 space_state=0;
	
	void Start () {
		
	}
	
	void Update () {
		
		//如果按下W或上方向键
		if(Input.GetKey(KeyCode.W))
		{
			//以MoveSpeed的速度向正前方移动
			this.transform.Translate(Vector3.forward*MoveSpeed*Time.deltaTime,Space.World);
		}
		if (Input.GetKey(KeyCode.S))
		{
			this.transform.Translate(Vector3.back * MoveSpeed*Time.deltaTime,Space.World);
		}
		
		//如果按下A或左方向键
		if (Input.GetKey(KeyCode.A))
		{
			//以RotateSpeed为速度向左旋转
			this.transform.Translate(Vector3.left*MoveSpeed*Time.deltaTime,Space.World);
		} 
		if (Input.GetKey(KeyCode.D))
		{
			this.transform.Translate(Vector3.right*MoveSpeed*Time.deltaTime,Space.World);
		}
		if (Input.GetKeyDown(KeyCode.Space))
		{
			this.transform.Translate(Vector3.up*JumpSpeed*Time.deltaTime,Space.World);
		}
		if (Input.GetKey(KeyCode.Q))
		{
			this.transform.Rotate(Vector3.right*RotateSpeed);
		}

		if (Input.GetKey(KeyCode.E))
		{
			this.transform.Rotate(Vector3.left*RotateSpeed);
		}
		if (Input.GetKey(KeyCode.Z))
		{
			this.transform.Rotate(Vector3.forward*RotateSpeed);
		}
		
		if (Input.GetKey(KeyCode.C))
		{
			this.transform.Rotate(Vector3.back*RotateSpeed);
		}

	}
}
