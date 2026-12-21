// Guest-only loopback smoke test, no credentials or commands sent.
package main
import("net";"net/http";"crypto/tls";"time";"fmt";"bufio";"bytes";"io";"encoding/binary";"os")
func main(){
 var c net.Conn; var e error;scheme:="https"
 if len(os.Args)>1{scheme="http";c,e=net.Dial("tcp","127.0.0.1:7681")}else{c,e=tls.Dial("tcp","127.0.0.1:7681",&tls.Config{InsecureSkipVerify:true})};if e!=nil{panic(e)}
 defer c.Close();c.SetDeadline(time.Now().Add(5*time.Second))
 fmt.Fprint(c,"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:7681\r\nOrigin: "+scheme+"://127.0.0.1:7681\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Protocol: tty\r\n\r\n")
 r:=bufio.NewReader(c);res,err:=http.ReadResponse(r,nil);if err!=nil{panic(err)};fmt.Println(res.Status)
 if res.StatusCode!=101{os.Exit(1)}
 msg:=[]byte("{\"AuthToken\":\"\",\"columns\":80,\"rows\":24}")
 key:=[]byte{42,123,13,17};for i:=range msg{msg[i]^=key[i%4]}
 c.Write(append(append([]byte{0x82,128|byte(len(msg))},key...),msg...))
 for i:=0;i<16;i++{
 a,err:=r.ReadByte();if err!=nil{fmt.Println(err);break};b,_:=r.ReadByte()
 sz:=uint16(b&127);if sz==126{binary.Read(r,binary.BigEndian,&sz)}
 frame:=make([]byte,sz);io.ReadFull(r,frame)
 fmt.Printf("WS %d len=%d\n",a,sz)
 if bytes.Contains(frame,[]byte("login:")){fmt.Println("LOGIN_PROMPT_OK");return}
 }
 os.Exit(2)
}
