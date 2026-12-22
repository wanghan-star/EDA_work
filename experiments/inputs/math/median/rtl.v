module median(input [8:0] a,b,c,d,e, output reg [8:0] mid, spread);
reg [8:0] v [0:4];
reg [8:0] t;
integer i,j;
always @* begin
    v[0]=a; v[1]=b; v[2]=c; v[3]=d; v[4]=e;
    t=0;
    for(i=0;i<4;i=i+1)
        for(j=0;j<4-i;j=j+1)
            if(v[j]>v[j+1]) begin
                t=v[j];
                v[j]=v[j+1];
                v[j+1]=t;
            end
    mid=v[2];
    spread=v[4]-v[0];
end
endmodule
