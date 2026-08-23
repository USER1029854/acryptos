// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;
interface IPool {
  function swap(address recipient, bool zeroForOne, int256 amountSpecified, uint160 sqrtPriceLimitX96, bytes calldata data) external returns (int256, int256);
  function slot0() external view returns (uint160 sqrtPriceX96, int24 tick, uint16,uint16,uint16,uint8,bool);
  function token0() external view returns (address);
  function token1() external view returns (address);
}
interface IERC20 { function transfer(address,uint256) external returns(bool); function balanceOf(address) external view returns(uint256); function approve(address,uint256) external returns(bool);}
contract Manip {
  address public pool; address public t0; address public t1;
  function init(address _pool) external { pool=_pool; t0=IPool(_pool).token0(); t1=IPool(_pool).token1(); }
  function doSwap(bool zeroForOne, int256 amt) external returns (int256 a0,int256 a1){
    uint160 lim = zeroForOne ? 4295128740 : 1461446703485210103287273052203988822378723970341;
    (a0,a1)=IPool(pool).swap(address(this), zeroForOne, amt, lim, "");
  }
  function uniswapV3SwapCallback(int256 a0,int256 a1,bytes calldata) external {
    if(a0>0) IERC20(t0).transfer(msg.sender, uint256(a0));
    if(a1>0) IERC20(t1).transfer(msg.sender, uint256(a1));
  }
  function pancakeV3SwapCallback(int256 a0,int256 a1,bytes calldata) external {
    if(a0>0) IERC20(t0).transfer(msg.sender, uint256(a0));
    if(a1>0) IERC20(t1).transfer(msg.sender, uint256(a1));
  }
  function tick() external view returns (int24 t){ (,t,,,,,)=IPool(pool).slot0(); }
}
